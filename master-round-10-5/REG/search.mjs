// Browser and Node compatible. Pass parsed search.json only. No 3D dependency.
export const normalize = s => (s ?? '').toString().toLowerCase()
  .normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[’']/g,'')
  .replace(/&/g,' and ').replace(/[^a-z0-9]+/g,' ').trim()

export function createSearch(records) {
  const ids = new Map()
  const terms = records.map(row => {
    if (typeof row.id !== 'string' || ids.has(row.id)) throw Error('invalid or duplicate building ID')
    ids.set(row.id,row)
    const name = normalize(row.name)
    const aliases = row.aliases.map(normalize)
    const address = normalize(row.address)
    return {row,name,aliases,address,text:[name,...aliases,address].join(' ')}
  })
  return function search(input) {
    const raw = String(input ?? '').trim()
    if (ids.has(raw)) return [ids.get(raw)]
    const term = normalize(raw)
    if (!term) return []
    const words = term.split(' ')
    const groups = [[],[],[],[],[]]
    for (const {row,name,aliases,address,text} of terms) {
      if (name===term) groups[0].push(row)
      else if (aliases.includes(term)) groups[1].push(row)
      else if (address===term) groups[2].push(row)
      else if (name.startsWith(term)) groups[3].push(row)
      else if (words.every(w=>text.includes(w))) groups[4].push(row)
    }
    return groups.flat()
  }
}
