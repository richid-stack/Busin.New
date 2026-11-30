import { readFileSync } from 'node:fs'

const assert = (c: any, m: string) => { console.log(c ? 'PASS' : 'FAIL', m); if (!c) process.exitCode = 1 }
const read = (f: string) => readFileSync(f, 'utf8')

// The pane clears the chosen part when you click empty space in it. A slide thumbnail sits inside that space, so its click must not
// reach it (as the document and sheet views already do), or choosing slide 3 is undone at once and the deck snaps back to slide 1.
const pane = read('src/components/work/WorkPane.vue')
assert(/class="flex-1 min-h-0[^"]*"[\s\S]{0,200}@click="select\(null\)"/.test(pane) || pane.includes('@click="select(null)"'), 'the pane clears the chosen part on a click in empty space')
const slides = read('src/components/work/SlidesView.vue')
assert(/@click\.stop="go\(i \+ 1\)"/.test(slides), 'a slide thumbnail stops its click, so choosing a slide sticks')
assert(!/@click="go\(/.test(slides), 'no slide thumbnail lets its click through to the pane')
for (const f of ['DocumentView', 'SheetView']) assert(/@click\.stop="/.test(read(`src/components/work/${f}.vue`)), `${f} also stops clicks on the parts it lets you choose`)
