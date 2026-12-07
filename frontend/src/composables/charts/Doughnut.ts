/*
 * Copyright (c) 2025 Rackslab
 *
 * This file is part of Slurm-web.
 *
 * SPDX-License-Identifier: MIT

*/
import { isDark } from '@/composables/Appearance'
import { onMounted, onUnmounted, useTemplateRef, watch } from 'vue'
import { Chart } from 'chart.js/auto'
import type { ChartOptions } from 'chart.js'

export default function useDoughnutChart(
  canvasRef: string,
  labels: { name: string; color: string }[],
  data: number[]
) {
  const chartCanvas = useTemplateRef<HTMLCanvasElement>(canvasRef)

  let chart: Chart | null = null
  const genericOptions: ChartOptions = {
    responsive: true,

    plugins: {
      legend: {
        position: 'top'
      }
    }
  }

  function updateData(data: number[]) {
    if (!chart) return
    chart.options.color = isDark.value ? '#b1bdd2' : '#4b586e'
    chart.data.datasets = [
      {
        data: data,
        backgroundColor: labels.map((label) => label.color),
        borderColor: isDark.value ? '#232e40' : '#fff',
        rotation: 180
      }
    ]
    chart.update()
  }

  onMounted(() => {
    if (chartCanvas.value) {
      chart = new Chart(chartCanvas.value, {
        type: 'doughnut',
        data: {
          labels: labels.map((label) => label.name),
          datasets: []
        },
        options: genericOptions
      })
      updateData(data)
    }
  })

  watch(isDark, () => updateData((chart?.data.datasets[0]?.data as number[]) ?? data))
  onUnmounted(() => chart?.destroy())

  return { updateData }
}
