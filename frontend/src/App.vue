<!--
  Copyright (c) 2023-2024 Rackslab

  This file is part of Slurm-web.

  SPDX-License-Identifier: MIT
-->

<script setup lang="ts">
import { RouterView } from 'vue-router'
import LanguageSelector from './components/LanguageSelector.vue'
import NotificationsPanel from './components/notifications/NotificationsPanel.vue'
</script>

<template>
  <div class="flex justify-end bg-gray-50 px-4 py-2 dark:bg-gray-900">
    <LanguageSelector />
  </div>
  <RouterView />
  <NotificationsPanel />
</template>
