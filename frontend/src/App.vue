<!--
  Copyright (c) 2023-2024 Rackslab

  This file is part of Slurm-web.

  SPDX-License-Identifier: MIT
-->

<script setup lang="ts">
import { RouterView } from 'vue-router'
import { onBeforeUnmount } from 'vue'
import { initializeAppearance } from '@/composables/Appearance'
import AppearanceSelector from './components/AppearanceSelector.vue'
import LanguageSelector from './components/LanguageSelector.vue'
import NotificationsPanel from './components/notifications/NotificationsPanel.vue'
const stopAppearance = initializeAppearance()
onBeforeUnmount(stopAppearance)
</script>

<template>
  <header class="workspace-toolbar">
    <div class="workspace-title">Slurm-web</div>
    <div class="workspace-controls">
      <LanguageSelector />
      <AppearanceSelector />
    </div>
  </header>
  <RouterView />
  <NotificationsPanel />
</template>
