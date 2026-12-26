// Run with Node and yjs 13.6.27 installed beside this file. Bytes are Uint8Array lengths.
import assert from 'node:assert/strict'
import * as Y from 'yjs'

function text(prefix, number) {
  return prefix + ' ' + String(number).padStart(7, '0')
}

function change(doc, index, turn) {
  const titles = doc.getMap('titles')
  const lines = doc.getArray('lines')
  doc.transact(() => {
    titles.set('1', text('note', turn))
    lines.delete(index, 1)
    lines.insert(index, [text('line', turn)])
  })
}

function measure(count, rounds, full) {
  const doc = new Y.Doc()
  const lines = doc.getArray('lines')
  lines.insert(0, Array.from({length: count}, (_, i) => text('item', i + 1)))
  doc.getMap('tags').set('work', true)
  const index = count / 2
  change(doc, index, 1)
  const seed = Y.encodeStateAsUpdate(doc)
  let bytes = 0
  const saves = []
  function store(update) {
    bytes += update.length
    if (!full) saves.push(update)
  }
  if (!full) doc.on('update', store)
  const start = performance.now()
  for (let turn = 2; turn < rounds + 2; ++turn) {
    change(doc, index, turn)
    if (full) store(Y.encodeStateAsUpdate(doc))
  }
  const nanos = Math.round((performance.now() - start) * 1e6 / rounds)
  console.log(full ? 'full' : 'update', count, rounds, seed.length, nanos, bytes / rounds)

  const peer = new Y.Doc()
  Y.applyUpdate(peer, full ? Y.encodeStateAsUpdate(doc) : seed)
  for (const update of saves) Y.applyUpdate(peer, update)
  assert.equal(peer.getMap('titles').get('1'), text('note', rounds + 1))
  assert.equal(peer.getArray('lines').get(index), text('line', rounds + 1))
  assert.equal(peer.getArray('lines').length, count)
  assert.equal(peer.getMap('tags').get('work'), true)
}

for (const [count, rounds] of [[100, 1000], [5000, 100], [100000, 10]]) {
  measure(count, rounds, true)
  measure(count, rounds, false)
}

// An older client forwards an unknown field through a full save.
const v2 = new Y.Doc()
v2.getMap('stars').set('1', true)
const old = new Y.Doc()
Y.applyUpdate(old, Y.encodeStateAsUpdate(v2))
old.getMap('titles').set('1', 'notes')
const back = new Y.Doc()
Y.applyUpdate(back, Y.encodeStateAsUpdate(old))
assert.equal(back.getMap('stars').get('1'), true)
assert.equal(back.getMap('titles').get('1'), 'notes')
