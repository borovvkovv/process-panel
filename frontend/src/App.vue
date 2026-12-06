<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { addProject, fetchProjects, openFolderDialog } from './api'
import type { Project } from './api'

const projects = ref<Project[]>([])
const error = ref('')
const busy = ref(false)
const loading = ref(true)

function errorMessage(cause: unknown): string {
  return cause instanceof Error ? cause.message : 'Не удалось выполнить действие'
}

async function loadProjects(): Promise<void> {
  try {
    projects.value = await fetchProjects()
    error.value = ''
  } catch (cause) {
    error.value = errorMessage(cause)
  }
}

async function addFolder(): Promise<void> {
  if (busy.value) {
    return
  }
  busy.value = true
  error.value = ''
  try {
    const selected = await openFolderDialog()
    if (selected.path === null) {
      return
    }
    await addProject(selected.path)
    await loadProjects()
  } catch (cause) {
    error.value = errorMessage(cause)
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  await loadProjects()
  loading.value = false
})
</script>

<template>
  <main class="panel">
    <header class="panel__header">
      <div>
        <h1 class="panel__title">Проекты</h1>
        <p class="panel__hint">Добавьте папку проекта, чтобы видеть его процессы.</p>
      </div>
      <button class="button" type="button" :disabled="busy" @click="addFolder">
        {{ busy ? 'Выбираем папку…' : 'Добавить' }}
      </button>
    </header>

    <p v-if="error" class="notice notice--error" role="alert">{{ error }}</p>

    <p v-if="loading" class="notice">Загрузка…</p>
    <p v-else-if="projects.length === 0" class="notice">
      Проектов пока нет. Нажмите «Добавить» и выберите папку.
    </p>
    <ul v-else class="projects">
      <li v-for="project in projects" :key="project.id" class="project">
        <span class="project__name">{{ project.name }}</span>
        <span class="project__path">{{ project.path }}</span>
      </li>
    </ul>
  </main>
</template>
