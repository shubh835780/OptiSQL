import * as fs from 'fs';
import * as path from 'path';
import { createHash, verify as verifySignature } from 'crypto';

export interface IntegrityResult {
  /** true when every bundled agent file matches the publisher's signature. */
  ok: boolean;
  /** true when the build has NO signed manifest at all (e.g. a dev build). */
  unsigned: boolean;
  /** Files whose content differs from the signed manifest (empty when ok). */
  mismatched: string[];
  /** Extended explanation for the user. */
  detail: string;
}

interface IntegrityManifest {
  version: number;
  publicKey: { alg: string; spkiBase64: string };
  files: Record<string, string>;
  signature: string;
}

/** Normalize CRLF (Windows checkout) to LF so hashes match cross-platform. */
function normalize(data: Buffer): string {
  return data.toString('utf8').replace(/\r\n/g, '\n');
}

/**
 * The publisher's Ed25519 public key, PINNED as a compile-time constant.
 *
 * We verify the signature against THIS key, never the key embedded in
 * integrity.json. A manifest carries its own public key by design, but an
 * attacker who re-signs with their own key would otherwise make a tampered
 * build self-consistent and pass. Pinning defeats that: the runtime demands a
 * signature from exactly this one key. The private key held by the publisher
 * is the only thing that can produce it, so a build that verifies here is
 * provably the publisher's build.
 *
 * Generated 2026-08-29. Never change this without producing a new signed build.
 */
const PUBLISHER_PUBLIC_KEY_SPKI =
  'MCowBQYDK2VwAyEAgoKHgLpIiCbWCwLMFUoqG4TSWW+mlVBFJW8RV2chyqY=';

/**
 * Verifies that the bundled Python agent files under `agent/` are byte-for-byte
 * identical to what the publisher signed. Protects against a repackaged or
 * tampered .vsix (someone edits agent/*.py to inject code, then republishes it
 * under a different name).
 *
 * Result semantics:
 *  - ok=true   -> a genuine publisher build; the agent runs.
 *  - unsigned  -> no manifest (a dev/unsigned build); the agent may run but
 *                 the user is warned. Not a tamper signal on its own.
 *  - ok=false & !unsigned -> a definite tamper or impersonation; the agent is
 *                 BLOCKED.
 *
 * Detection, not prevention — the Open VSX namespace ownership claim is the
 * real prevention layer.
 */
export class Integrity {
  constructor(private readonly agentDir: string) {}

  get manifestPath(): string {
    return path.join(this.agentDir, 'integrity.json');
  }

  /** Reads, parses and verifies the signature; returns null when any step fails. */
  verify(): IntegrityResult {
    if (!fs.existsSync(this.manifestPath)) {
      return {
        ok: false,
        unsigned: true,
        mismatched: [],
        detail:
          'No integrity manifest found in this build. This copy was not signed ' +
          'by the publisher.',
      };
    }

    let manifest: IntegrityManifest;
    try {
      manifest = JSON.parse(
        fs.readFileSync(this.manifestPath, 'utf8')
      ) as IntegrityManifest;
    } catch {
      return {
        ok: false,
        unsigned: false,
        mismatched: [],
        detail: 'The integrity manifest is unreadable or corrupt.',
      };
    }

    // Verify the signature against the PINNED publisher key, never the key a
    // manifest embeds. A manifest is self-consistent by construction, so using
    // its own key would let an attacker re-sign with their key and pass.
    const body = JSON.parse(JSON.stringify(manifest));
    delete body.signature;
    const payload = Buffer.from(JSON.stringify(body), 'utf8');
    const pubKey = Buffer.from(PUBLISHER_PUBLIC_KEY_SPKI, 'base64');
    const sig = Buffer.from(manifest.signature, 'base64');

    let valid = false;
    try {
      // Ed25519 uses the one-shot verify() with a null algorithm in Node >= 22.
      valid = verifySignature(
        null,
        payload,
        { key: pubKey, format: 'der', type: 'spki' },
        sig
      );
    } catch {
      valid = false;
    }

    if (!valid) {
      const keyDiffers =
        manifest.publicKey?.spkiBase64 !== PUBLISHER_PUBLIC_KEY_SPKI;
      return {
        ok: false,
        unsigned: false,
        mismatched: [],
        detail: keyDiffers
          ? 'This build was signed with a DIFFERENT key, not the publisher\'s. ' +
            'It is not the publisher\'s build — it may be impersonating the ' +
            'extension or was repackaged by someone else.'
          : 'Signature check FAILED. This build does not match the publisher\'s ' +
            'signature — it may have been modified by someone other than the ' +
            'author.',
      };
    }

    // Signature is valid; now confirm each file still matches its hash.
    const mismatched: string[] = [];
    for (const [rel, expected] of Object.entries(manifest.files)) {
      const file = path.join(this.agentDir, rel);
      if (!fs.existsSync(file)) {
        mismatched.push(rel);
        continue;
      }
      const actual = createHash('sha256')
        .update(normalize(fs.readFileSync(file)))
        .digest('hex');
      if (actual !== expected) {
        mismatched.push(rel);
      }
    }

    if (mismatched.length) {
      return {
        ok: false,
        unsigned: false,
        mismatched,
        detail:
          `The signature is genuine (this is a publisher build), but ${mismatched.length} ` +
          'bundled file(s) differ from the signed original. This build has been ' +
          're-packaged or altered after signing.',
      };
    }

    return {
      ok: true,
      unsigned: false,
      mismatched: [],
      detail: 'All bundled agent files match the publisher\'s signed manifest.',
    };
  }
}
