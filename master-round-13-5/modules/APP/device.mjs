// Desktop windows can be narrow. Keep the same policy in portrait, landscape,
// on a tablet with an attached pointer, and in the renderer frame.
export const touchOnly = navigator.userAgentData?.mobile === true ||
 /iPhone|iPod|iPad|Android/i.test(navigator.userAgent) ||
 (navigator.platform==='MacIntel' && navigator.maxTouchPoints>1) ||
 matchMedia('(pointer: coarse) and (hover: none)').matches
