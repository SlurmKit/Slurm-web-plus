import { flushPromises, mount } from '@vue/test-utils'
import { expect, test, vi } from 'vitest'
import AdvancedOperations from '@/components/management/AdvancedOperations.vue'
import LanguageSelector from '@/components/LanguageSelector.vue'
import { locale } from '@/locales'

const mocks = vi.hoisted(() => ({ operations: vi.fn(), request: vi.fn() }))
vi.mock('@/stores/runtime', () => ({
  useRuntimeStore: () => ({ hasClusterPermission: () => true })
}))
vi.mock('@/composables/GatewayAPI', () => ({
  useGatewayAPI: () => ({
    managementOperations: mocks.operations,
    managementRequest: mocks.request
  })
}))

test('selects a language and executes a Slurm operation with typed fields', async () => {
  const operation = {
    path: '/slurm/v0.0.45/job/{job_id}',
    method: 'POST',
    summary: 'Update job',
    parameters: [],
    body: {
      required: true,
      fields: [{ name: 'nice', type: 'integer', required: true, enum: [], description: '' }]
    }
  }
  mocks.operations.mockResolvedValue([operation])
  mocks.request.mockResolvedValue({ status: 200, data: { errors: [] } })
  const selector = mount(LanguageSelector)
  const wrapper = mount(AdvancedOperations, { props: { cluster: 'demo' } })
  try {
    await selector.get('select').setValue('zh-CN')
    expect(wrapper.get('summary').text()).toBe('Slurm 高级操作')
    expect(localStorage.getItem('slurm-web.locale')).toBe('zh-CN')
    const details = wrapper.get('details')
    details.element.open = true
    await details.trigger('toggle')
    await flushPromises()
    const select = wrapper.findAll('select')[1]!
    await select.get('option:nth-child(2)').setValue()
    await wrapper.get('input[type="text"]').setValue('42')
    await wrapper.get('input[type="number"]').setValue('-100')
    expect(mocks.request).not.toHaveBeenCalled()
    await wrapper.findAll('input[type="checkbox"]')[1]!.setValue(true)
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(mocks.request).toHaveBeenCalledWith('demo', {
      method: 'POST',
      path: operation.path,
      params: { job_id: '42' },
      query: {},
      body: { nice: -100 }
    })
    expect(wrapper.text()).toContain('HTTP 200')
  } finally {
    wrapper.unmount()
    selector.unmount()
    locale.value = 'en'
  }
})
