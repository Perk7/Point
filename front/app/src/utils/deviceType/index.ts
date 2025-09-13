export function getDeviceType(): 'mobile'|'desktop' {
  const userAgent = navigator.userAgent.toLowerCase();
  const isMobile = /mobile|iphone|ipad|ipod|android|blackberry|mini|windows\sce|palm/i.test(userAgent);
 
  if (isMobile) {
    return "mobile";
  } else {
    return "desktop";
  }
}

export function isTouchDevice(): boolean {
  return 'ontouchstart' in window || 
      navigator.maxTouchPoints > 0 || 
      window.matchMedia('(pointer: coarse)').matches
}