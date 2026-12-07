<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import { languages, locale, t } from '@/locales'
</script>

<template>
  <label class="inline-flex items-center gap-2 text-sm text-gray-700 dark:text-gray-200">
    <span>{{ t('Language') }}</span>
    <select
      v-model="locale"
      class="rounded-md border-gray-300 py-1 text-sm dark:border-gray-600 dark:bg-gray-800"
    >
      <option v-for="(name, code) in languages" :key="code" :value="code" :lang="code">
        {{ name }}
      </option>
    </select>
  </label>
</template>
