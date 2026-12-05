import fs from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const temp=await fs.mkdtemp(path.join(os.tmpdir(),'pa03-negative-'));
const owner=`pa03-verifier-${process.pid}`;
await fs.writeFile(path.join(temp,'.owned-by-verifier'),owner);
const stem='24120218_24120486_24120245_24120205';
const out=path.join(temp,'submissions/PA03');
const result={baseline:'PASS',cases:[]};
try {
  for(const part of ['scripts','backend/app/models','backend/app/db','docs','submissions/PA03']) {
    await fs.mkdir(path.dirname(path.join(temp,part)),{recursive:true});
    await fs.cp(path.join(root,part),path.join(temp,part),{recursive:true});
  }
  await fs.mkdir(path.join(temp,'tasks'));
  const localRuntime=path.join(root,'tools/pa03/node_modules');
  const runtime=process.env.PA03_NODE_MODULES || await fs.access(localRuntime).then(()=>localRuntime,()=>'/home/tran-nhat-truong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules');
  const env={...process.env,PA03_NODE_MODULES:runtime,PA03_PROOF_DIR:path.join(temp,'proof')};
  const run=()=>spawnSync(process.execPath,[path.join(temp,'scripts/verify_pa03.mjs')],{env,cwd:temp,encoding:'utf8',timeout:180000,maxBuffer:4*1024*1024});
  const baseline=run();
  assert.equal(baseline.status,0,`Isolated baseline failed: ${baseline.stdout}\n${baseline.stderr}`);
  assert(baseline.stdout.includes('"status": "PASS"'),'Baseline verifier did not return a result');
  const files={md:path.join(out,stem+'.md'),html:path.join(out,stem+'.html')};
  const originals={md:await fs.readFile(files.md,'utf8'),html:await fs.readFile(files.html,'utf8')};
  const cases=[
    ['wrong_nullable','md','| `author_id` | INTEGER | Không |','| `author_id` | INTEGER | Có |','Dictionary mismatch articles.author_id'],
    ['wrong_html_contribution','html','25%','100%','Markdown/HTML table content mismatch'],
    ['broken_dialog_restore','html','if(origin&&content.firstElementChild)','if(!origin&&content.firstElementChild)','Missing restored SVG'],
    ['wrong_column_type','md','| `author_id` | INTEGER |','| `author_id` | TEXT |','Dictionary mismatch articles.author_id'],
    ['owner_unhides_through_draft','md','    DraftHidden --> Hidden : publish [Owner, valid]','    DraftHidden --> Hidden : publish [Owner, valid]\n    DraftHidden --> Published : publish [Owner, valid]','Owner can bypass hidden moderation'],
    ['wrong_identifying_relation','md','USERS ||..o{ ARTICLES','USERS ||--o{ ARTICLES','ERD cardinality/identifying/FK mismatch'],
  ];
  for(const [name,file,before,after,expected] of cases) {
    assert(originals[file].includes(before),`Mutation target missing ${name}`);
    try {
      await fs.writeFile(files[file],originals[file].replace(before,after));
      const tested=run();
      const log=(tested.stdout||'')+'\n'+(tested.stderr||'');
      assert(tested.status!==0 && log.includes(expected),`Mutation ${name} was not caught for its intended reason: ${log}`);
      result.cases.push({name,detected:true,reason:expected});
    } finally {await fs.writeFile(files[file],originals[file]);}
  }
  await fs.writeFile(path.join(root,'tasks/pa03-mutation-validation.json'),JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify(result,null,2));
} finally {
  assert(temp.startsWith(path.join(os.tmpdir(),'pa03-negative-')));
  assert.equal(await fs.readFile(path.join(temp,'.owned-by-verifier'),'utf8'),owner);
  await fs.rm(temp,{recursive:true});
}
