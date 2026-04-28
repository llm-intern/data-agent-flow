import { useEffect, useRef, type FC } from 'react'
import * as echarts from 'echarts'

type EChartPreviewProps = {
  option: any
  height?: number
}

const EChartPreview: FC<EChartPreviewProps> = ({ option, height = 180 }) => {
  const elRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!elRef.current || !option)
      return

    const chart = echarts.init(elRef.current)
    chart.setOption(option, true)

    const resize = () => chart.resize()
    window.addEventListener('resize', resize)

    return () => {
      window.removeEventListener('resize', resize)
      chart.dispose()
    }
  }, [option])

  if (!option || Object.keys(option).length === 0) {
    return (
      <div style={{
        height,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: '#64748b',
        fontSize: 12,
      }}>
        暂无可视化数据
      </div>
    )
  }

  return <div ref={elRef} style={{ width: '100%', height }} />
}

export default EChartPreview
