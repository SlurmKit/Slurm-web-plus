<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import type { SlurmOperationField } from '@/composables/GatewayAPI'
import { t } from '@/locales'

defineProps<{ field: SlurmOperationField; path?: boolean }>()
const value = defineModel<string | number>({ default: '' })
const inputClass =
  'mt-1 block w-full rounded-md border-gray-300 dark:border-gray-600 dark:bg-gray-800'
</script>

<template>
  <label class="block">
    {{ field.name }}<span v-if="field.required" aria-hidden="true"> *</span>
    <select
      v-if="field.type === 'boolean' || (field.enum.length && field.type !== 'array')"
      v-model="value"
      :class="inputClass"
      :required="field.required"
    >
      <option value="">{{ t('Choose a value') }}</option>
      <template v-if="field.type === 'boolean'">
        <option value="true">{{ t('Yes') }}</option>
        <option value="false">{{ t('No') }}</option>
      </template>
      <option v-for="option in field.enum" v-else :key="String(option)" :value="String(option)">
        {{ option }}
      </option>
    </select>
    <textarea
      v-else-if="!path && ['object', 'array', 'json'].includes(field.type)"
      v-model="value"
      :class="inputClass"
      rows="2"
      :placeholder="field.type === 'array' ? '[]' : '{}'"
      :required="field.required"
    />
    <input
      v-else
      v-model="value"
      :class="inputClass"
      :type="!path && ['integer', 'number'].includes(field.type) ? 'number' : 'text'"
      :step="field.type === 'integer' ? '1' : 'any'"
      :required="field.required"
    />
    <span v-if="field.description" class="mt-1 block text-xs text-gray-500 dark:text-gray-400">{{
      field.description
    }}</span>
  </label>
</template>
