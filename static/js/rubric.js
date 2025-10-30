document.addEventListener('DOMContentLoaded', async ()=>{
  const editorDiv = document.getElementById('editor')

  async function loadRubric(){
    const res = await fetch('/api/rubric')
    if (!res.ok) { editorDiv.textContent = 'Could not load rubric.json'; return }
    const j = await res.json()
    editorDiv.textContent = JSON.stringify(j, null, 2)
  }

  await loadRubric()
})
