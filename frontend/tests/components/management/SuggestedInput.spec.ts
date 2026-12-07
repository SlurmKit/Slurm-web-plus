import { mount } from '@vue/test-utils'
import { expect, test } from 'vitest'
import SuggestedInput from '@/components/management/SuggestedInput.vue'

test('retains typed input while loading candidates and completes the current node', async () => {
  const wrapper = mount(SuggestedInput, {
    props: { name: 'nodes', label: 'Nodes', initial: '', options: [], multiple: true }
  })
  const input = wrapper.get('input')
  await input.setValue('node01, gpu')
  expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  await wrapper.setProps({ options: ['node01', 'gpu02', 'cpu02'] })
  expect(wrapper.get('[role="option"]').text()).toBe('gpu02')
  await wrapper.get('[role="option"]').trigger('click')
  expect(input.element.value).toBe('node01, gpu02')
  expect(wrapper.find('[role="listbox"]').exists()).toBe(false)
  await input.setValue('node[01-04]')
  expect(input.element.value).toBe('node[01-04]')
})
