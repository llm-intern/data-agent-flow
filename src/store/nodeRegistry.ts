/**
 * Dynamic Node Registry - fetches node schemas from backend and
 * generates panels dynamically instead of hardcoding.
 */
import { type ParamSchema } from '../types'

const API_BASE = 'http://localhost:8000/api'

export type NodeRegistrySchema = {
  type: string
  category: string
  label: string
  description: string
  inputs: any[]
  outputs: any[]
  params: ParamSchema[]
  version?: number
  resource_defaults?: Record<string, any>
}

// In-memory cache of node schemas
let _registryCache: Record<string, NodeRegistrySchema> = {}
let _loaded = false

export async function fetchNodeRegistry(): Promise<Record<string, NodeRegistrySchema>> {
  if (_loaded) return _registryCache

  try {
    const resp = await fetch(`${API_BASE}/nodes/schema`)
    const data = await resp.json()
    const schemas: Record<string, NodeRegistrySchema> = {}
    for (const s of data.schemas || []) {
      schemas[s.node_type] = {
        type: s.node_type,
        category: s.category,
        label: s.label,
        description: s.description || '',
        inputs: s.inputs || [],
        outputs: s.outputs || [],
        params: s.params || [],
        version: s.version,
      }
    }
    _registryCache = schemas
    _loaded = true
    return schemas
  } catch (err) {
    console.error('Failed to fetch node registry:', err)
    return {}
  }
}

export function getRegistryCache(): Record<string, NodeRegistrySchema> {
  return _registryCache
}

export function getNodeSchema(nodeType: string): NodeRegistrySchema | null {
  return _registryCache[nodeType] || null
}

export function isRegistryLoaded(): boolean {
  return _loaded
}
