<!--
  Copyright (c) 2023-2024 Rackslab

  This file is part of Slurm-web.

  SPDX-License-Identifier: MIT
-->

<script setup lang="ts">
import { t } from '@/locales'
import { RouterLink } from 'vue-router'
import { Dialog, DialogPanel } from '@headlessui/vue'
import {
  BoltIcon,
  CalendarIcon,
  Cog6ToothIcon,
  HomeIcon,
  PlayCircleIcon,
  CpuChipIcon,
  SwatchIcon,
  XMarkIcon,
  UserGroupIcon
} from '@heroicons/vue/24/outline'
import { TagIcon } from '@heroicons/vue/16/solid'

import { useRuntimeStore } from '@/stores/runtime'
import { useRuntimeConfiguration } from '@/plugins/runtimeConfiguration'
import { useBranding } from '@/composables/Branding'

const { entry } = defineProps<{
  entry: string
}>()

const sidebarOpen = defineModel<boolean>()

const runtimeStore = useRuntimeStore()
const runtimeConfiguration = useRuntimeConfiguration()
const { logoAlt, logoHorizontal, logoHorizontalDark } = useBranding()
const navigation: Array<{
  name: string
  route: string
  icon: typeof HomeIcon
  permissions: string[]
}> = [
  { name: 'Dashboard', route: 'dashboard', icon: HomeIcon, permissions: ['stats-view'] },
  {
    name: 'Jobs',
    route: 'jobs',
    icon: PlayCircleIcon,
    permissions: [
      'jobs-view',
      'jobs-own-view',
      'jobs-coord-view',
      'jobs-past-view',
      'jobs-past-own-view',
      'jobs-past-coord-view'
    ]
  },
  { name: 'Resources', route: 'resources', icon: CpuChipIcon, permissions: ['nodes-view'] },
  { name: 'QOS', route: 'qos', icon: SwatchIcon, permissions: ['qos-view'] },
  {
    name: 'Reservations',
    route: 'reservations',
    icon: CalendarIcon,
    permissions: ['reservations-view']
  },
  {
    name: 'Accounts',
    route: 'accounts',
    icon: UserGroupIcon,
    permissions: ['associations-view']
  },
  {
    name: 'Scheduling',
    route: 'scheduling',
    icon: BoltIcon,
    permissions: ['diag-view']
  }
]
</script>

<template>
  <component
    :is="sidebarOpen ? Dialog : 'div'"
    :open="sidebarOpen || undefined"
    :class="sidebarOpen ? 'fixed inset-0 z-[70] lg:hidden' : 'desktop-navigation'"
    :aria-label="sidebarOpen ? t('Main navigation') : undefined"
    @close="sidebarOpen = false"
  >
    <div v-if="sidebarOpen" class="fixed inset-0 bg-black/50" aria-hidden="true" />
    <component
      :is="sidebarOpen ? DialogPanel : 'div'"
      class="material-navigation"
      :class="{ 'material-navigation-mobile': sidebarOpen }"
      data-main-menu
    >
      <div class="flex items-center justify-between gap-3 px-3 py-3">
        <div class="min-w-0">
          <img
            :src="logoHorizontal"
            :alt="logoAlt"
            class="h-9 max-w-36 object-contain object-left dark:hidden"
          />
          <img
            :src="logoHorizontalDark"
            :alt="logoAlt"
            class="hidden h-9 max-w-36 object-contain object-left dark:block"
          />
        </div>
        <button
          v-if="sidebarOpen"
          type="button"
          :aria-label="t('Close sidebar')"
          class="material-icon-button"
          @click="sidebarOpen = false"
        >
          <XMarkIcon class="size-5" aria-hidden="true" />
        </button>
      </div>
      <nav :aria-label="t('Main navigation')" class="flex min-h-0 flex-1 flex-col">
        <ul class="space-y-1">
          <li v-for="item in navigation" :key="item.route">
            <RouterLink
              v-if="runtimeStore.hasAnyPermission(item.permissions)"
              :to="{ name: item.route }"
              class="material-nav-link"
              :class="{ 'material-nav-current': item.route === entry }"
              :aria-current="item.route === entry ? 'page' : undefined"
              @click="sidebarOpen = false"
            >
              <component :is="item.icon" class="size-5 shrink-0" aria-hidden="true" />
              {{ t(item.name) }}
            </RouterLink>
          </li>
        </ul>
        <div class="mt-auto pt-4">
          <RouterLink
            :to="{ name: 'settings' }"
            class="material-nav-link"
            @click="sidebarOpen = false"
          >
            <Cog6ToothIcon class="size-5 shrink-0" aria-hidden="true" />
            {{ t('Settings') }}
          </RouterLink>
        </div>
      </nav>
      <div class="mt-3 flex items-center gap-1 px-4 text-xs text-[var(--ui-muted)]">
        <TagIcon class="size-3" aria-hidden="true" /> {{ runtimeConfiguration.version }}
      </div>
    </component>
  </component>
</template>
