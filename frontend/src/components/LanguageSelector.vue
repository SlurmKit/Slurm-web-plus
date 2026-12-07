<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import { languages, locale, t } from '@/locales'
</script>

<template>
  <label class="inline-flex items-center gap-2 text-sm text-gray-700 dark:text-gray-200">
    <span class="language-label">{{ t('Language') }}</span>
    <select
      v-model="locale"
      class="rounded-full border-[var(--ui-outline)] bg-[var(--ui-card)] py-1 text-sm text-[var(--ui-on-surface)]"
    >
      <option v-for="(name, code) in languages" :key="code" :value="code" :lang="code">
        {{ name }}
      </option>
    </select>
  </label>
</template>
