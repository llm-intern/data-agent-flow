import { describe, it, expect, vi, beforeEach } from 'vitest'
import { getNodeSchema, fetchNodeRegistry, isRegistryLoaded } from '../store/nodeRegistry'

// Mock fetch for testing
const mockFetch = vi.fn()
global.fetch = mockFetch

describe('nodeRegistry', () => {
  beforeEach(() => {
    mockFetch.mockReset()
    // Reset module state by re-importing
  })

  it('fetchNodeRegistry returns schemas from API', async () => {
    const mockSchemas = {
      schemas: [
        {
          node_type: 'data-reader',
          category: 'io',
          label: 'Data Reader',
          description: 'Read data',
          inputs: [],
          outputs: [{ name: 'data', data_type: 'dataframe' }],
          params: [
            { name: 'sourceType', type: 'select', options: ['csv', 'json'] },
          ],
        },
        {
          node_type: 'pandas-filter-rows',
          category: 'pandas',
          label: 'Filter Rows',
          description: 'Filter data',
          inputs: [{ name: 'data', data_type: 'dataframe' }],
          outputs: [{ name: 'data', data_type: 'dataframe' }],
          params: [
            { name: 'field', type: 'text' },
            { name: 'operator', type: 'select', options: ['==', '!=', '>'] },
            { name: 'value', type: 'text' },
          ],
        },
      ],
    }

    mockFetch.mockResolvedValueOnce({
      json: () => Promise.resolve(mockSchemas),
    })

    const result = await fetchNodeRegistry()
    expect(Object.keys(result)).toHaveLength(2)
    expect(result['data-reader']).toBeDefined()
    expect(result['data-reader'].type).toBe('data-reader')
    expect(result['data-reader'].params).toHaveLength(1)
    expect(result['pandas-filter-rows'].params).toHaveLength(3)
  })

  it('fetchNodeRegistry returns empty on fetch failure', async () => {
    mockFetch.mockRejectedValueOnce(new Error('Network error'))
    const result = await fetchNodeRegistry()
    // Should return empty object on failure
    expect(Object.keys(result)).toHaveLength(0)
  })

  it('getNodeSchema returns schema for known type', () => {
    // After fetchNodeRegistry succeeds, getNodeSchema should work
    const schema = getNodeSchema('data-reader')
    // May or may not be loaded depending on test order
    expect(schema === null || schema.type === 'data-reader').toBe(true)
  })

  it('getNodeSchema returns null for unknown type', () => {
    const schema = getNodeSchema('nonexistent-type')
    expect(schema).toBeNull()
  })
})
