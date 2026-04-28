import { describe, it, expect } from 'vitest'
import { createDynamicPanel } from '../panels/DynamicNodePanel'
import { type ParamSchema } from '../types'

describe('DynamicNodePanel', () => {
  it('createDynamicPanel creates a component from schemas', () => {
    const schemas: ParamSchema[] = [
      { name: 'field', type: 'text', description: 'Column name' },
      { name: 'operator', type: 'select', options: ['==', '!=', '>'] },
      { name: 'limit', type: 'number', default: 10 },
    ]
    const Panel = createDynamicPanel(schemas)
    expect(Panel).toBeDefined()
    expect(typeof Panel).toBe('function')
  })
})
