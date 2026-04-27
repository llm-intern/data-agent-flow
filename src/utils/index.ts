let idCounter = 0

export const genId = (prefix = 'node') => {
  idCounter += 1
  return `${prefix}_${Date.now()}_${idCounter}`
}

export const getKeyboardKeyNameBySystem = (key: string) => {
  const isMac = navigator.platform.toUpperCase().includes('MAC')
  if (key === 'ctrl')
    return isMac ? '⌘' : 'Ctrl'
  if (key === 'alt')
    return isMac ? '⌥' : 'Alt'
  if (key === 'shift')
    return isMac ? '⇧' : 'Shift'
  return key
}