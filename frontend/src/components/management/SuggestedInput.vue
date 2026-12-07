<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { t } from '@/locales'

const props = defineProps<{
  name: string
  label: string
  initial: string
  options: string[]
  multiple?: boolean
  required?: boolean
  placeholder?: string
}>()
const value = ref(props.initial)
const opened = ref(false)
const active = ref(-1)
const id = useId()
const tokens = computed(() => (props.multiple ? value.value.split(',') : [value.value]))
const search = computed(() => (tokens.value.at(-1) ?? '').trim().toLowerCase())
const matches = computed(() =>
  props.options
    .filter(
      (option) =>
        option.toLowerCase().includes(search.value) &&
        !tokens.value.slice(0, -1).some((token) => token.trim() === option)
    )
    .slice(0, 8)
)
const expanded = computed(() => opened.value && matches.value.length > 0)

function showOptions() {
  opened.value = true
  active.value = -1
}

function choose(option: string) {
  const prefix = tokens.value
    .slice(0, -1)
    .map((token) => token.trim())
    .filter(Boolean)
  value.value = [...prefix, option].join(', ')
  opened.value = false
  active.value = -1
}

function handleKey(event: KeyboardEvent) {
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    if (!matches.value.length) return
    event.preventDefault()
    opened.value = true
    const delta = event.key === 'ArrowDown' ? 1 : -1
    active.value =
      active.value === -1
        ? delta === 1
          ? 0
          : matches.value.length - 1
        : (active.value + delta + matches.value.length) % matches.value.length
  } else if (event.key === 'Enter' && expanded.value && matches.value[active.value]) {
    event.preventDefault()
    choose(matches.value[active.value]!)
  } else if (event.key === 'Escape' && expanded.value) {
    event.stopPropagation()
    opened.value = false
  }
}
</script>

<template>
  <div class="relative">
    <input
      v-model="value"
      :name="name"
      :aria-label="label"
      :aria-expanded="expanded"
      :aria-controls="expanded ? id : undefined"
      :aria-activedescendant="expanded && active >= 0 ? `${id}-${active}` : undefined"
      :required="required"
      :placeholder="placeholder"
      class="material-input"
      role="combobox"
      aria-autocomplete="list"
      autocomplete="off"
      @focus="showOptions"
      @input="showOptions"
      @blur="opened = false"
      @keydown="handleKey"
    />
    <ul
      v-if="expanded"
      :id="id"
      role="listbox"
      :aria-label="t('Suggestions')"
      class="suggestion-popup"
    >
      <li
        v-for="(option, index) in matches"
        :id="`${id}-${index}`"
        :key="option"
        role="option"
        :aria-selected="active === index"
        @mousedown.prevent
        @click="choose(option)"
      >
        {{ option }}
      </li>
    </ul>
  </div>
</template>
