import { mount, flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, test, vi } from 'vitest'
import ManagementAction from '@/components/management/ManagementAction.vue'

const mocks = vi.hoisted(() => ({ allowed: vi.fn(), manage: vi.fn(), reportInfo: vi.fn() }))
vi.mock('@/stores/runtime', () => ({
  useRuntimeStore: () => ({ hasClusterPermission: mocks.allowed, reportInfo: mocks.reportInfo })
}))
vi.mock('@/composables/GatewayAPI', () => ({ useGatewayAPI: () => ({ manage: mocks.manage }) }))

const stubs = {
  Dialog: { template: '<div><slot /></div>' },
  DialogPanel: { template: '<div><slot /></div>' },
  DialogTitle: { template: '<h2><slot /></h2>' }
}

describe('ManagementAction', () => {
  beforeEach(() => {
    mocks.allowed.mockReset().mockReturnValue(true)
    mocks.manage.mockReset().mockResolvedValue({ operation: 'qos-save' })
  })

  test('requires the matching cluster permission', () => {
    mocks.allowed.mockReturnValue(false)
    const wrapper = mount(ManagementAction, {
      props: { cluster: 'cluster-a', action: 'qosCreate' }
    })
    expect(mocks.allowed).toHaveBeenCalledWith('cluster-a', 'qos-manage')
    expect(wrapper.find('button').exists()).toBe(false)
  })

  test('updates priority from the resource form and omits other unedited values', async () => {
    const wrapper = mount(ManagementAction, {
      props: {
        cluster: 'cluster-a',
        action: 'qosEdit',
        initial: { name: 'delivery', priority: 25, description: 'Existing', max_wall_minutes: 60 }
      },
      global: { stubs }
    })
    await wrapper.get('button').trigger('click')
    expect(wrapper.get('details').attributes()).not.toHaveProperty('open')
    expect(wrapper.get('input[name="name"]').attributes()).toHaveProperty('readonly')
    await wrapper.get('input[name="priority"]').setValue('30')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(mocks.manage).toHaveBeenCalledWith(
      'cluster-a',
      'qos-save',
      { name: 'delivery', priority: 30 },
      undefined
    )
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  test('edits association limits while preserving the selected association identity', async () => {
    const wrapper = mount(ManagementAction, {
      props: {
        cluster: 'cluster-a',
        action: 'associationEdit',
        initial: { account: 'research', user: 'alice', partition: 'gpu' }
      },
      global: { stubs }
    })
    await wrapper.get('button').trigger('click')
    expect(wrapper.get('input[name="account"]').attributes()).toHaveProperty('readonly')
    await wrapper.get('input[name="max_jobs"]').setValue('2')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(mocks.manage).toHaveBeenCalledWith(
      'cluster-a',
      'association-save',
      {
        account: 'research',
        user: 'alice',
        partition: 'gpu',
        max_jobs: 2
      },
      undefined
    )
  })

  test('does not run destructive action before confirmation', async () => {
    const wrapper = mount(ManagementAction, {
      props: { cluster: 'cluster-a', action: 'nodeDrain', target: 'node11' },
      global: { stubs }
    })
    await wrapper.get('button').trigger('click')
    expect(mocks.manage).not.toHaveBeenCalled()
    await wrapper.get('input[name="reason"]').setValue('Maintenance')
    await wrapper.get('form').trigger('submit')
    await flushPromises()
    expect(mocks.manage).toHaveBeenCalledWith(
      'cluster-a',
      'node-drain',
      { reason: 'Maintenance' },
      'node11'
    )
  })
})
