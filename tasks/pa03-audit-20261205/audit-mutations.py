import json,os,shutil,subprocess
from pathlib import Path
root=Path(__file__).parent
out=root/'submissions/PA03'
stem='24120218_24120486_24120245_24120205'
md=out/(stem+'.md'); html=out/(stem+'.html')
originals={md:md.read_text(),html:html.read_text()}
node='/home/tran-nhat-truong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node'
cases=[
 ('wrong_nullable',md,'| `author_id` | INTEGER | Không |','| `author_id` | INTEGER | Có |'),
 ('wrong_html_contribution',html,'25%','100%'),
 ('broken_dialog_restore',html,'if(origin&&content.firstElementChild)','if(!origin&&content.firstElementChild)'),
 ('wrong_column_type_control',md,'| `author_id` | INTEGER |','| `author_id` | TEXT |'),
]
results=[]
try:
 for name,file,before,after in cases:
  assert before in originals[file],name
  file.write_text(originals[file].replace(before,after,1))
  proof=root/'mutations'/name
  proof.mkdir(parents=True,exist_ok=True)
  shutil.copy('/tmp/devconnect-pa03-proof/build-metadata.json',proof/'build-metadata.json')
  env=os.environ|{'PA03_PROOF_DIR':str(proof)}
  p=subprocess.run([node,'scripts/verify_pa03.mjs'],cwd=root,env=env,capture_output=True,text=True)
  (proof/'verifier.log').write_text(p.stdout+p.stderr)
  results.append({'mutation':name,'verifierExit':p.returncode,'detected':p.returncode!=0})
  file.write_text(originals[file])
finally:
 for file,text in originals.items():file.write_text(text)
(root/'mutation-results.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
