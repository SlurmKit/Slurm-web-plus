<!-- SPDX-License-Identifier: MIT -->
<script setup lang="ts">
import { ComputerDesktopIcon, MoonIcon, SunIcon } from '@heroicons/vue/24/outline'
import { appearance, appearances } from '@/composables/Appearance'
import { t } from '@/locales'

const icons = { system: ComputerDesktopIcon, light: SunIcon, dark: MoonIcon }
const labels = { system: 'Follow system', light: 'Light mode', dark: 'Dark mode' }
</script>

<template>
  <div role="group" :aria-label="t('Appearance')" class="appearance-control">
    <button
      v-for="mode in appearances"
      :key="mode"
      type="button"
      :aria-label="t(labels[mode])"
      :title="t(labels[mode])"
      :aria-pressed="appearance === mode"
      @click="appearance = mode"
    >
      <component :is="icons[mode]" class="size-[18px]" aria-hidden="true" />
    </button>
  </div>
</template>
