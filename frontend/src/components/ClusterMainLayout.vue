<!--
  Copyright (c) 2023-2024 Rackslab

  This file is part of Slurm-web.

  SPDX-License-Identifier: MIT
-->

<script setup lang="ts">
import { t } from '@/locales'
import { RouterLink } from 'vue-router'
import { onMounted, ref } from 'vue'
import type { Ref } from 'vue'
import { useRuntimeStore } from '@/stores/runtime'
import { useRuntimeConfiguration } from '@/plugins/runtimeConfiguration'
import { useAuthStore } from '@/stores/auth'
import {
  Bars3Icon,
  ArrowRightStartOnRectangleIcon,
  ServerStackIcon
} from '@heroicons/vue/24/outline'
import { ChevronRightIcon } from '@heroicons/vue/20/solid'
import MainMenu from '@/components/MainMenu.vue'
import ClustersPopOver from '@/components/ClustersPopOver.vue'

type BreadcrumbPart = {
  title: string
  routeName?: string
}

const { menuEntry, cluster, breadcrumb } = defineProps<{
  menuEntry: string
  cluster: string
  breadcrumb: BreadcrumbPart[]
}>()

const clusterNotFound: Ref<boolean> = ref(false)
const sidebarOpen = ref(false)
const runtimeStore = useRuntimeStore()
const runtimeConfiguration = useRuntimeConfiguration()
const authStore = useAuthStore()

onMounted(() => {
  if (!runtimeStore.checkClusterAvailable(cluster)) {
    clusterNotFound.value = true
  }
})
</script>

<template>
  <MainMenu :entry="menuEntry" v-model="sidebarOpen" />
  <div class="workspace-content">
    <div class="cluster-toolbar">
      <button
        type="button"
        class="material-icon-button mobile-nav-trigger"
        @click="sidebarOpen = true"
      >
        <span class="sr-only">{{ t('Open sidebar') }}</span>
        <Bars3Icon class="h-6 w-6" aria-hidden="true" />
      </button>

      <div class="flex min-w-0 flex-1 gap-x-2 self-stretch sm:gap-x-4">
        <div class="relative flex min-w-0 flex-1 items-center">
          <ClustersPopOver :cluster="cluster" />
          <span
            v-for="breadcrumbPart in breadcrumb"
            :key="breadcrumbPart.title"
            class="flex min-w-0 items-center"
          >
            <ChevronRightIcon class="h-4 w-5 shrink-0 text-gray-400" aria-hidden="true" />
            <router-link
              v-if="breadcrumbPart.routeName"
              :to="{ name: breadcrumbPart.routeName }"
              class="truncate text-[var(--ui-on-surface)]"
              >{{ t(breadcrumbPart.title) }}</router-link
            >
            <span v-else class="truncate text-[var(--ui-on-surface)]">{{
              t(breadcrumbPart.title)
            }}</span>
          </span>
        </div>
        <div class="flex items-center gap-x-4 lg:gap-x-6">
          <!-- Selects clusters button-->
          <RouterLink :to="{ name: 'clusters' }" custom v-slot="{ navigate }">
            <button
              v-if="runtimeStore.getAllowedClusters().length > 1"
              @click="navigate"
              role="link"
              :aria-label="t('Select a cluster')"
              class="material-icon-button"
            >
              <ServerStackIcon class="h-6 w-6" />
            </button>
          </RouterLink>

          <!-- Separator -->
          <div class="hidden lg:block lg:h-6 lg:w-px lg:bg-gray-900/10" aria-hidden="true" />

          <!-- Profile -->
          <span v-if="runtimeConfiguration.authentication" class="hidden lg:flex lg:items-center">
            <span
              class="m-2 text-sm leading-6 font-semibold text-gray-900 dark:text-gray-200"
              aria-hidden="true"
            >
              {{ authStore.fullname }}
            </span>
          </span>

          <!-- Signout button -->
          <RouterLink
            v-if="runtimeConfiguration.authentication"
            :to="{ name: 'signout' }"
            custom
            v-slot="{ navigate }"
          >
            <button
              @click="navigate"
              role="link"
              :aria-label="t('Sign out')"
              class="material-icon-button"
            >
              <ArrowRightStartOnRectangleIcon class="h-6 w-6" />
            </button>
          </RouterLink>
        </div>
      </div>
    </div>

    <main class="workspace-main" tabindex="-1">
      <div class="px-4 sm:px-6 lg:px-8">
        <div v-if="clusterNotFound">{{ t('Cluster not found') }}</div>
        <div v-else class="home">
          <slot></slot>
        </div>
      </div>
    </main>
  </div>
</template>
