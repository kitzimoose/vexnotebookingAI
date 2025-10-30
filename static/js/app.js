document.addEventListener('DOMContentLoaded', function () {
  const chat = document.getElementById('chat')
  const convertForm = document.getElementById('convertForm')
  const gradeForm = document.getElementById('gradeForm')
  const pdfInput = document.getElementById('pdfInput')
  const rubricInput = document.getElementById('rubricInput')
  const lastNotebook = document.getElementById('lastNotebookPath')

  function pushMessage(text, cls='user'){
    const d = document.createElement('div')
    d.className = cls
    d.textContent = text
    chat.appendChild(d)
    chat.scrollTop = chat.scrollHeight
  }

  convertForm.addEventListener('submit', async (e)=>{
    e.preventDefault()
    if (!pdfInput.files.length) { pushMessage('Select a PDF first', 'error'); return }
    pushMessage('Uploading PDF and converting...', 'user')
    const fd = new FormData()
    fd.append('pdf', pdfInput.files[0])
    const res = await fetch('/api/convert', { method: 'POST', body: fd })
    const j = await res.json()
    if (res.ok) {
      pushMessage('Converted: ' + j.notebook, 'assistant')
      lastNotebook.value = j.notebook
    } else {
      pushMessage('Convert error: ' + JSON.stringify(j), 'error')
    }
  })

  gradeForm.addEventListener('submit', async (e)=>{
    e.preventDefault()
    if (!lastNotebook.value) { pushMessage('No converted notebook path found', 'error'); return }
    if (!rubricInput.files.length) { pushMessage('Select a rubric JSON file', 'error'); return }
    pushMessage('Uploading rubric and grading...', 'user')
    const fd = new FormData()
    fd.append('notebook_path', lastNotebook.value)
    fd.append('rubric', rubricInput.files[0])
    const res = await fetch('/api/grade', { method: 'POST', body: fd })
    const j = await res.json()
    if (res.ok) {
      pushMessage('Grade report: ' + JSON.stringify(j.report, null, 2), 'assistant')
    } else {
      pushMessage('Grade error: ' + JSON.stringify(j), 'error')
    }
  })
})
