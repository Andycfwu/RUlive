const shapes={
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6',
 moon:'M21 14A9.5 9.5 0 0 1 10 3 9.5 9.5 0 1 0 21 14z',
 layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17h.01',
 plus:'M5 12h14M12 5v14',minus:'M5 12h14',left:'M15 6l-6 6 6 6',right:'M9 6l6 6-6 6',up:'M6 15l6-6 6 6',down:'M6 9l6 6 6-6',close:'M6 6l12 12M6 18L18 6',
 full:'M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6',
 home:'M3 10l9-8 9 8v10a1 1 0 0 1-1 1h-5v-8H9v8H4a1 1 0 0 1-1-1z',
 cube:'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10',
 map:'M2 6l7-3 6 3 7-3v15l-7 3-6-3-7 3zM9 3v15M15 6v15',
 walk:'M16 4a1.7 1.7 0 1 1-3.4 0 1.7 1.7 0 1 1 3.4 0M5.5 13l1.2-4 5.5-2 4 5h3M12 8l-2 6 4.5 3 1 5M10 14l-2 4-4 3',
 download:'M12 3v13M7 11l5 5 5-5M4 16v5h16v-5',
 camera:'M3 7h4l2-3h6l2 3h4v13H3z M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
 refresh:'M4 10a8.5 8.5 0 1 1 1 7M4 4v6h6',
 solo:'M3 8V3h5M16 3h5v5M21 16v5h-5M8 21H3v-5M8 8h8v8H8z',
 building:'M5 21V3h14v18M2 21h20M9 7h1m4 0h1M9 11h1m4 0h1M10 21v-6h4v6',
 pin:'M12 22C8 17 4 14 4 9a8 8 0 0 1 16 0c0 5-4 8-8 13M15 9a3 3 0 1 1-6 0 3 3 0 0 1 6 0'
}
export const icon=(name,d=18)=>`<svg aria-hidden="true" width="${d}" height="${d}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${shapes[name]}"/></svg>`
for(const el of document.querySelectorAll('[data-i]')){
 el.innerHTML=icon(el.dataset.i,el.closest('.version,#actions')?15:19)
 if(el.title)el.setAttribute('aria-label',el.title)
}
