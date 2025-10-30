document.addEventListener('DOMContentLoaded', function(){
  const convEl = document.getElementById('convertedList')
  const repsEl = document.getElementById('reportsList')
  const subsEl = document.getElementById('submittedList')
  const apiStatus = document.getElementById('apiKeyStatus')
  const form = document.getElementById('submitForm')
  const input = document.getElementById('submitInput')

  async function loadLists(){
    const res = await fetch('/api/list')
    const j = await res.json()
    convEl.innerHTML = ''
    for (const f of j.converted || []){
      const li = document.createElement('li')
      const a = document.createElement('a')
      a.href = `/api/download/converted/${encodeURIComponent(f)}`
      a.textContent = f
      li.appendChild(a)
      // preview link
      const sp = document.createElement('span')
      sp.style.marginLeft = '8px'
      const pv = document.createElement('a')
      pv.href = `/api/preview/html/${encodeURIComponent(f)}`
      pv.target = '_blank'
      pv.textContent = 'Preview'
      pv.style.fontSize = '0.9em'
      pv.style.marginLeft = '6px'
      sp.appendChild(pv)
      li.appendChild(sp)
      convEl.appendChild(li)
    }
    repsEl.innerHTML = ''
    for (const f of j.reports || []){
      const li = document.createElement('li')
      const a = document.createElement('a')
      a.href = `/api/download/report/${encodeURIComponent(f)}`
      a.textContent = f
      li.appendChild(a)
      repsEl.appendChild(li)
    }
    subsEl.innerHTML = ''
    for (const f of j.submitted || []){
      const li = document.createElement('li')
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
