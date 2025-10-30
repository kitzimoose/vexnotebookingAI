document.addEventListener('DOMContentLoaded', function(){
  const convEl = document.getElementById('convertedList')
  const repsEl = document.getElementById('reportsList')
  const subsEl = document.getElementById('submittedList')
  const apiStatus = document.getElementById('apiKeyStatus')
  const form = document.getElementById('submitForm')
  const input = document.getElementById('submitInput')
  const grid = document.getElementById('convertedGrid')
  const previewFrame = document.getElementById('previewFrame')

  async function loadLists(){
    const res = await fetch('/api/list')
    const j = await res.json()
    grid.innerHTML = ''
    for (const f of j.converted || []){
      const card = document.createElement('div')
      card.className = 'card'
      const title = document.createElement('div')
      title.className = 'card-title'
      title.textContent = f
      const actions = document.createElement('div')
      actions.className = 'card-actions'
      const dl = document.createElement('a')
      dl.href = `/api/download/converted/${encodeURIComponent(f)}`
      dl.textContent = 'Download'
      const pv = document.createElement('button')
      pv.textContent = 'Preview'
      pv.addEventListener('click', ()=>{
        previewFrame.src = `/api/preview/html/${encodeURIComponent(f)}`
      })
      const gradeBtn = document.createElement('button')
      gradeBtn.textContent = 'Grade'
      gradeBtn.addEventListener('click', async ()=>{
        // POST the notebook path to /api/grade
        const body = new FormData()
        // tell server to grade the converted notebook by path
        body.append('notebook_path', `converted/${f}`)
        const r = await fetch('/api/grade', { method: 'POST', body })
        const j = await r.json()
        if (r.ok){
          alert('Grading complete: see console for report')
          console.log('report for', f, j.report)
        } else {
          alert('Grading failed: '+JSON.stringify(j))
        }
      })
      actions.appendChild(dl)
      actions.appendChild(pv)
      actions.appendChild(gradeBtn)
      card.appendChild(title)
      card.appendChild(actions)
      grid.appendChild(card)
    }

    repsEl.innerHTML = ''
    for (const f of j.reports || []){
      const li = document.createElement('div')
      li.className = 'report-row'
      const a = document.createElement('a')
      a.href = `/api/download/report/${encodeURIComponent(f)}`
      a.textContent = f
      li.appendChild(a)
      repsEl.appendChild(li)
    }

    subsEl.innerHTML = ''
    for (const f of j.submitted || []){
      const li = document.createElement('div')
      const a = document.createElement('a')
      a.href = `/api/download/submitted/${encodeURIComponent(f)}`
      a.textContent = f
      li.appendChild(a)
      subsEl.appendChild(li)
    }
    apiStatus.textContent = j.api_key_in_use ? 'API key set on server' : 'API key NOT set (placeholder present)'
  }

  form.addEventListener('submit', async (e)=>{
    e.preventDefault()
    if (!input.files.length) return alert('Select a notebook (.ipynb) to submit')
    const fd = new FormData()
    fd.append('notebook', input.files[0])
    const res = await fetch('/api/submit', { method: 'POST', body: fd })
    const j = await res.json()
    if (res.ok){
      alert('Submitted: ' + j.saved)
      input.value = ''
      loadLists()
    } else {
      alert('Submit failed: ' + JSON.stringify(j))
    }
  })

  loadLists()
})
