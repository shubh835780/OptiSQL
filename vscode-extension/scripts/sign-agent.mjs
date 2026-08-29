#!/usr/bin/env node
/**
 * Build-time integrity signer for the OptiSQL extension.
 *
 * Hashes every file under agent/ (the bundled Python runtime) and signs the
 * resulting manifest with an Ed25519 private key. The signature is written to
 * `agent/integrity.json` which ships inside the .vsix.
 *
 * At runtime the extension re-hashes the agent files and verifies the signed
 * manifest, so any tampering (someone editing agent/*.py and repackaging) is
 * detected and the user is warned.
 *
 * Usage
 *   node scripts/sign-agent.mjs                         # read key from env
 *   node scripts/sign-agent.mjs --key path/to/key.pem   # load key from a file
 *
 * The private key is NEVER committed. Generate it once and keep it somewhere
 * secure e.g. a password manager. Set OPTISQL_SIGNING_KEY (or pass --key).
 *
 *   node -e "const c=require('crypto');const {privateKey}=c.generateKeyPairSync('ed25519');require('fs').writeFileSync('signing-key.pem', privateKey.export({type:'pkcs8',format:'pem'}));console.log('wrote signing-key.pem — KEEP THIS PRIVATE');"
 */
import { createHash, createPrivateKey, sign } from 'node:crypto';
import { readFileSync, writeFileSync, readdirSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = join(fileURLToPath(import.meta.url), '..');
const root = join(__dirname, '..');
const agentDir = join(root, 'agent');
const outFile = join(agentDir, 'integrity.json');

/** Recursively collect files under a dir, ignoring the output file itself. */
function collectFiles(dir, base = dir) {
  const out = [];
  for (const name of readdirSync(dir).sort()) {
    const full = join(dir, name);
    const rel = relative(base, full).replace(/\\\\/g, '/');
    if (statSync(full).isDirectory()) {
      // Skip Python bytecode caches and venvs — not part of the source.
      if (name === '__pycache__' || name === 'venv' || name === '.venv') {
        continue;
      }
      out.push(...collectFiles(full, base));
    } else if (rel !== 'integrity.json' && !rel.endsWith('.pyc')) {
      out.push(rel);
    }
  }
  return out;
}

/** Normalize Windows CRLF to LF so a fresh checkout hashes identically. */
function normalize(data) {
  return data.toString('utf8').replace(/\r\n/g, '\n');
}

// The public key pinned in src/integrity.ts. The signer embeds THIS key in the
// manifest so the two never drift; the runtime verifies against this constant,
// not whatever a manifest claims. Keep in sync with integrity.ts.
const PUBLISHER_PUBLIC_KEY_SPKI =
  'MCowBQYDK2VwAyEAgoKHgLpIiCbWCwLMFUoqG4TSWW+mlVBFJW8RV2chyqY=';

function main() {
  let keyPem;
  const arg = process.argv.findIndex((a) => a === '--key');
  if (arg !== -1) {
    keyPem = readFileSync(process.argv[arg + 1], 'utf8');
  } else {
    if (!process.env.OPTISQL_SIGNING_KEY) {
      console.error(
        '[sign-agent] No OPTISQL_SIGNING_KEY set and no --key provided.\n' +
          '[sign-agent] Generate a key first: see the instructions at the top of this file.'
      );
      process.exit(1);
    }
    keyPem = process.env.OPTISQL_SIGNING_KEY;
  }

  const privateKey = createPrivateKey(keyPem);

  const files = collectFiles(agentDir);
  const payload = {};
  for (const rel of files) {
    const data = normalize(readFileSync(join(agentDir, rel)));
    payload[rel] = createHash('sha256').update(data).digest('hex');
  }

  const manifest = {
    version: 1,
    // The public key is intentionally public — it only *verifies* authenticity.
    // The runtime verifies against the pinned constant in integrity.ts, and we
    // embed the SAME key here so the manifest stays self-consistent.
    publicKey: { alg: 'Ed25519', spkiBase64: PUBLISHER_PUBLIC_KEY_SPKI },
    files: payload,
  };

  const signature = sign(null, Buffer.from(JSON.stringify(manifest), 'utf8'), privateKey);

  writeFileSync(
    outFile,
    JSON.stringify(
      { ...manifest, signature: signature.toString('base64') },
      null,
      2
    ) + '\n'
  );

  console.log(
    `[sign-agent] Signed ${files.length} agent file(s) -> agent/integrity.json`
  );
}

main();
