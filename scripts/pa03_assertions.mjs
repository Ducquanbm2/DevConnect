import assert from 'node:assert/strict';

export function validateDictionary(markdown, schema) {
  for (const table of schema.tables) {
    const section = markdown.split(new RegExp(`### 4\\.2\\.\\d+\\. Bảng ${table.name}\\n`))[1]?.split('\n### ')[0];
    assert(section, `Missing table ${table.name}`);
    for (const col of table.columns) {
      const row = section.split('\n').find(line => line.startsWith(`| \`${col.name}\` |`));
      assert(row, `Missing column ${table.name}.${col.name}`);
      const cells = row.split('|').slice(1, -1).map(value => value.trim());
      assert.deepEqual(cells.slice(0, 5), [
        `\`${col.name}\``, col.type, col.nullable ? 'Có' : 'Không', col.default, col.key,
      ], `Dictionary mismatch ${table.name}.${col.name}`);
    }
  }
}

export function validateDesign(markdown, schema) {
  const diagrams = [...markdown.matchAll(/```mermaid\n([\s\S]*?)\n```/g)].map(m => m[1]);
  assert.equal(diagrams.length, 12, 'Source diagram count');
  const erd = diagrams.filter(source => source.includes('erDiagram')).join('\n');
  const relations = [...erd.matchAll(/^\s*(\w+)\s+([|o}{]+)(--|\.\.)([|o}{]+)\s+(\w+)\s*:\s*(\w+)\s*$/gm)]
    .map(([,parent,one,style,many,child,fk]) => ({parent,one,style,many,child,fk}));
  const expected = schema.tables.flatMap(table => table.columns.filter(c => c.fk).map(col => ({
    parent: col.fk.split('.')[0].toUpperCase(), one: col.nullable ? 'o|' : '||',
    style: col.key.split('; ').includes('PK') ? '--' : '..', many: 'o{',
    child: table.name.toUpperCase(), fk: col.name,
  })));
  expected.push(
    {parent:'USERS',one:'||',style:'..',many:'o{',child:'MEDIA_ASSETS',fk:'owner_id'},
    {parent:'ARTICLES',one:'o|',style:'..',many:'o{',child:'MEDIA_ASSETS',fk:'article_id'},
  );
  const key = item => `${item.child}.${item.fk}`;
  const sorted = items => items.sort((a,b) => key(a).localeCompare(key(b)));
  assert.deepEqual(sorted(relations), sorted(expected), 'ERD cardinality/identifying/FK mismatch');
  const states = diagrams.find(source => source.includes('stateDiagram-v2'));
  assert(states, 'Missing state machine');
  const transitions = [...states.matchAll(/^\s*(\w+|\[\*\])\s+-->\s+(\w+|\[\*\])(?:\s*:\s*(.*))?$/gm)]
    .map(([,from,to,label='']) => ({from,to,label}));
  assert(transitions.some(t => t.from==='Hidden' && t.to==='DraftHidden' && t.label.includes('Owner')));
  assert(transitions.some(t => t.from==='DraftHidden' && t.to==='Hidden' && t.label.includes('Owner')));
  assert(transitions.some(t => t.from==='Hidden' && t.to==='Published' && t.label.includes('Admin')));
  const reachable = new Set(['Hidden']);
  for (let changed=true;changed;) {
    changed=false;
    for (const t of transitions) {
      if (t.to==='[*]' || t.to==='Deleted' || !t.label.includes('Owner') || !reachable.has(t.from)) continue;
      if (!reachable.has(t.to)) {reachable.add(t.to);changed=true;}
    }
  }
  assert(!reachable.has('Published'), 'Owner can bypass hidden moderation in state graph');
  assert(markdown.includes('viewer_state=null') && markdown.includes('user_vote') && markdown.includes('saved'));
  assert(markdown.includes('private,no-store') && markdown.includes('đổi tài khoản'));
  assert(markdown.includes('"viewer_state":{"user_vote":1,"saved":true}'), 'Viewer-state JSON example');
  const implementation = diagrams.find(source => source.includes('class ArticleRouter'));
  assert(implementation && implementation.includes('ArticleRouter ..> ArticleService'), 'Expected UML dependency');
  assert(!implementation.includes(' --> '), 'Service uses must not become UML associations');
  return {diagrams, relations, transitions};
}
