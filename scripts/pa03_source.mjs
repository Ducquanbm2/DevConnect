import fs from 'node:fs/promises';
import path from 'node:path';
import {createHash} from 'node:crypto';

export const rendererVersion='12.4.1';

export async function sourceFingerprint(root, dictionary) {
  const hash=createHash('sha256');
  for(const file of ['docs/PA03-DesignReport.md','docs/design/D08-ui-prototype.html','scripts/build_pa03.mjs','scripts/pa03_schema.py']) {
    hash.update(file+'\0');hash.update(await fs.readFile(path.join(root,file)));hash.update('\0');
  }
  return hash.update(rendererVersion+'\0'+dictionary).digest('hex');
}
