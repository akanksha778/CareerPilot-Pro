const $=s=>document.querySelector(s);const state={profile:null,questions:[],answers:{},camera:null,stream:null,interviewStart:0};
const titles={study:'Find trusted learning resources.',assistant:'Ask for study and career guidance.',dashboard:'Your future, one step at a time.',career:'Find a career that fits you.',practice:'Practice makes progress.',resume:'Your resume, with a clearer story.',interview:'Practice before the real interview.',roadmap:'A plan you can actually follow.',profile:'Your profile, your direction.'};
function toast(m){const t=$('#toast');t.textContent=m;t.classList.add('show');setTimeout(()=>t.classList.remove('show'),2800)}
async function api(url,opts={}){const r=await fetch(url,opts);let d;try{d=await r.json()}catch{d={detail:'Unexpected server response'}}if(!r.ok)throw Error(d.detail||'Request failed');return d}
function esc(s=''){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function btn(text,action,kind=''){return `<button class="btn ${kind}" data-action="${action}">${text}</button>`}
function intro(title,desc){return `<div class="page-intro"><h2 style="font:800 18px Manrope;margin:0">${title}</h2><p>${desc}</p></div>`}
function stat(label,num,foot,icon){return `<div class="card stat"><div class="stat-label">${label}</div><div class="stat-number">${num}</div><div class="stat-foot">${foot}</div><div class="stat-icon">${icon}</div></div>`}
async function loadProfile(){state.profile=await api('/api/profile');$('#sideName').textContent=state.profile.name||'Student';$('#topAvatar').innerHTML=(state.profile.photo_data?'<img src="'+state.profile.photo_data+'" alt="Profile">':esc((state.profile.name||'S').trim()[0].toUpperCase())); if(state.profile.photo_data){$('#topAvatar').classList.add('photo-avatar')}else{$('#topAvatar').classList.remove('photo-avatar')}}
async function navigate(page){document.querySelectorAll('.nav').forEach(n=>n.classList.toggle('active',n.dataset.page===page));$('#pageTitle').textContent=titles[page]||'CareerPilot Pro';if(state.stream){state.stream.getTracks().forEach(t=>t.stop());state.stream=null}if(page==='dashboard')await dashboard();if(page==='career')await career();if(page==='study')await studyHub();if(page==='assistant')assistantPage();if(page==='practice')await practice();if(page==='resume')resume();if(page==='interview')interview();if(page==='roadmap')await roadmap();if(page==='profile')profile();window.scrollTo(0,0)}
async function dashboard(){const [p,prog,recs,road]=await Promise.all([api('/api/profile'),api('/api/progress'),api('/api/recommendations'),api('/api/roadmap')]);const avg=prog.quizzes.length?Math.round(prog.quizzes.reduce((a,q)=>a+q.accuracy,0)/prog.quizzes.length):0;const done=Math.min(100,prog.quizzes.length*8+prog.resume_analyses*5+prog.interviews_saved*5);$('#pageContent').innerHTML=`<div class="hero"><div class="card hero-main"><span class="pill">YOUR CAREER JOURNEY · PERSONALIZED</span><h2>Hi ${esc((p.name||'Student').split(' ')[0])}, your next opportunity starts here.</h2><p>Build in-demand skills, practice with purpose, and turn your learning into a portfolio employers can understand.</p>${btn('Explore my career path','career')}</div><div class="card hero-side"><div class="center"><div class="muted small">YOUR ACTIVITY SCORE</div><div class="progress-ring" style="--progress:${done}%"><strong>${done}%</strong></div><b style="font:700 13px Manrope">Keep your momentum going</b><p class="muted small">Complete a practice quiz, review your resume, or rehearse an interview today.</p></div></div></div><div class="grid stats">${stat('QUESTION BANK',prog.question_bank_size,'Across 12+ learning topics','▤')}${stat('QUIZ ATTEMPTS',prog.quizzes.length,'Your attempts are saved','✓')}${stat('LATEST ACCURACY',prog.quizzes[0]?prog.quizzes[0].accuracy+'%':'—',prog.quizzes[0]?'Latest practice result':'Take your first quiz','◌')}${stat('RESUME REVIEWS',prog.resume_analyses,'Analysis history saved','▧')}</div><div class="two-col"><div class="card"><div class="section-head"><div><h2>Quick launch</h2><p>Pick one useful action and get started.</p></div></div><div class="quick-grid"><button class="quick" data-action="practice"><div class="qicon">▤</div><b>Practice questions</b><p>Topic-wise MCQs, levels, score and explanations.</p></button><button class="quick" data-action="resume"><div class="qicon">▧</div><b>Resume studio</b><p>Upload a resume or scan a document with camera.</p></button><button class="quick" data-action="interview"><div class="qicon">◉</div><b>Mock interview</b><p>Role-specific prompts with camera and mic practice.</p></button><button class="quick" data-action="roadmap"><div class="qicon">⌁</div><b>Learning roadmap</b><p>Follow a focused four-week starter plan.</p></button></div></div><div class="card"><div class="section-head"><div><h2>Career matches</h2><p>Based on the skills saved in your profile.</p></div>${btn('View all','career','secondary')}</div><div class="list">${recs.slice(0,3).map(r=>`<div class="list-row"><div class="list-icon">✦</div><div style="flex:1"><b>${esc(r.title)}</b><small>${r.missing.length} skills to explore · ${r.match}% skill match</small><div class="match-line"><span style="width:${r.match}%"></span></div></div></div>`).join('')}</div></div></div><div class="card"><div class="section-head"><div><h2>Recent practice</h2><p>Small consistent attempts add up.</p></div>${btn('Practice now','practice','secondary')}</div>${prog.quizzes.length?`<div class="list">${prog.quizzes.slice(0,4).map(q=>`<div class="list-row"><div class="list-icon">✓</div><div><b>${esc(q.topic||'Mixed quiz')}</b><small>${q.score}/${q.total} correct · ${q.created_at}</small></div><div class="row-end">${q.accuracy}%</div></div>`).join('')}</div>`:`<div class="center muted" style="padding:22px">No quiz attempts yet. Your first one will appear here.</div>`}</div>`}
async function career(){const [recs,p]=await Promise.all([api('/api/recommendations'),api('/api/profile')]);$('#pageContent').innerHTML=`${intro('Career explorer','Compare roles, review the skills they need, and use your profile skills to see an indicative match. Matches are rule-based guidance, not a hiring prediction.')}<div class="card" style="margin-bottom:17px"><div class="section-head"><div><h2>Your current target</h2><p>Change this in My Profile to personalize your plan.</p></div>${btn('Edit profile','profile','secondary')}</div><span class="chip">${esc(p.target_role||'Not selected')}</span></div><div class="career-grid">${recs.map(r=>`<div class="card career-card"><div class="section-head"><span class="chip">${r.match}% skill match</span><span class="list-icon">✦</span></div><h3>${esc(r.title)}</h3><p>${esc(r.desc)}</p><div class="match-line"><span style="width:${r.match}%"></span></div><div class="small muted">Skills you have</div><div class="chips" style="margin:8px 0 14px">${r.matched.length?r.matched.map(s=>`<span class="chip green">${esc(s)}</span>`).join(''):'<span class="chip gray">Add skills in your profile</span>'}</div><div class="small muted">Skills to develop</div><div class="chips" style="margin:8px 0 14px">${r.missing.slice(0,6).map(s=>`<span class="chip gray">${esc(s)}</span>`).join('')}</div><b class="small">Project ideas</b><p>${r.projects.map(esc).join(' · ')}</p>${btn('See learning roadmap','roadmap','secondary')}</div>`).join('')}</div>`}
async function practice(){const [topics]=await Promise.all([api('/api/questions?limit=100')]);const names=[...new Set(topics.questions.map(q=>q.topic))];$('#pageContent').innerHTML=`${intro('Practice lab','Choose a subject and difficulty, attempt a focused quiz, then review every answer with an explanation. Your scores are saved to your progress history.')}<div class="card"><div class="toolbar"><label class="small muted">TOPIC </label><select id="quizTopic"><option>All</option>${names.map(n=>`<option>${esc(n)}</option>`).join('')}</select><label class="small muted">LEVEL </label><select id="quizLevel"><option>All</option><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select><label class="small muted">QUESTIONS </label><select id="quizLimit"><option>10</option><option selected>15</option><option>20</option><option>30</option><option>50</option></select>${btn('Start quiz','startQuiz')}</div><div class="chips"><span class="chip">${topics.total} available questions</span><span class="chip green">Instant feedback</span><span class="chip gray">Progress saved locally in project database</span></div></div><div id="quizArea" style="margin-top:16px"><div class="card center" style="padding:40px"><div style="font-size:32px;color:var(--purple)">▤</div><h2 style="margin:12px 0">Ready when you are</h2><p class="muted small">Choose a topic and level above to build your quiz.</p></div></div>`}
async function startQuiz(){const topic=$('#quizTopic').value,level=$('#quizLevel').value,limit=$('#quizLimit').value;const data=await api(`/api/questions?topic=${encodeURIComponent(topic)}&level=${encodeURIComponent(level)}&limit=${limit}`);if(!data.questions.length){toast('No questions found for this selection.');return}state.questions=data.questions;state.answers={};$('#quizArea').innerHTML=`<div class="section-head"><div><h2>${esc(topic)} practice</h2><p>${data.questions.length} questions · Choose one answer for each.</p></div><span class="chip">${esc(level)} level</span></div><form id="quizForm">${data.questions.map((q,i)=>`<div class="question"><div class="question-top"><span class="chip">Q${i+1}</span><span class="chip gray">${esc(q.topic)}</span><span class="chip gray">${esc(q.level)}</span></div><h3>${esc(q.question)}</h3><div class="options">${q.options.map((o,j)=>`<label class="option"><input type="radio" name="q${i}" value="${j}"> ${esc(o)}</label>`).join('')}</div></div>`).join('')}<div class="card" style="display:flex;align-items:center;justify-content:space-between;gap:12px"><span class="muted small">Unanswered questions will count as incorrect.</span><button class="btn" type="submit">Submit & review answers →</button></div></form>`;$('#quizForm').addEventListener('submit',submitQuiz);window.scrollTo(0,0)}
async function submitQuiz(e){e.preventDefault();const answers=state.questions.map((q,i)=>{const x=document.querySelector(`input[name="q${i}"]:checked`);return x?Number(x.value):-1});const topic=$('#quizTopic').value;const result=await api('/api/quiz/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question_ids:state.questions.map(q=>q.id),answers,topic})});$('#quizArea').innerHTML=`<div class="card"><div class="center"><div class="progress-ring" style="--progress:${result.accuracy}%"><strong>${result.accuracy}%</strong></div><h2>${result.score} / ${result.total} correct</h2><p class="muted small">${result.accuracy>=80?'Great work—keep challenging yourself.':result.accuracy>=50?'Good start. Review the explanations and try again.':'This is a learning checkpoint. Review each answer and retry.'}</p>${btn('Try another quiz','practice','secondary')}</div><hr style="border:0;border-top:1px solid var(--line);margin:20px 0"><h2>Answer review</h2>${result.details.map((d,i)=>`<div class="feedback"><b>${i+1}. ${esc(d.question)}</b><div class="${d.correct?'result-good':'result-bad'}" style="margin-top:6px">${d.correct?'✓ Correct':'✕ Not quite'} · Your answer: ${esc(d.your_answer)}</div><div>Correct answer: <b>${esc(d.correct_answer)}</b></div><div class="muted" style="margin-top:4px">${esc(d.explanation)}</div></div>`).join('')}</div>`;toast('Quiz result saved!')}
function resume(){ $('#pageContent').innerHTML=`${intro('Resume studio','Upload a text-based resume for a quick keyword and section review, or use your camera to capture a resume/document image. Camera capture is available in a secure context (localhost/HTTPS).')}<div class="two-col"><div class="card"><div class="section-head"><div><h2>Upload resume</h2><p>Supported: PDF, DOCX, TXT · Maximum 8 MB</p></div><span class="list-icon">▧</span></div><div class="dropzone"><div class="big-icon">↑</div><h3>Bring your resume in</h3><p>We check selectable text, skills, contact, education and project sections.<br>Rule-based feedback—not a guaranteed ATS score.</p><input type="file" id="resumeFile" accept=".pdf,.docx,.txt" style="max-width:100%;margin:10px auto"><div style="margin-top:10px">${btn('Analyze resume','analyzeResume')}</div></div><div id="resumeResult"></div></div><div class="card"><div class="section-head"><div><h2>Camera document scan</h2><p>Capture a resume or certificate image.</p></div><span class="list-icon">▣</span></div><div id="scanCamera" class="camera-box"><div class="camera-placeholder"><span>▣</span>Camera preview appears here<br><small>Allow camera permission when prompted.</small></div></div><div class="camera-actions">${btn('Open camera','openScanCamera','secondary')}${btn('Capture image','captureScan','ghost')}${btn('Download image','downloadScan','ghost')}</div><div id="scanNote" class="small muted" style="margin-top:10px">Captured image can be downloaded. For scanned-image text extraction, use the OCR action after capture.</div><div id="ocrArea" style="margin-top:12px"></div></div></div><div class="card"><h2>What the review checks</h2><div class="chips" style="margin-top:13px"><span class="chip">Contact details</span><span class="chip">Education</span><span class="chip">Projects / experience</span><span class="chip">Technical skills</span><span class="chip">Keyword suggestions</span></div></div>`}
async function analyzeResume(){const f=$('#resumeFile').files[0];if(!f){toast('Please select a resume file first.');return}const fd=new FormData();fd.append('file',f);$('#resumeResult').innerHTML='<div class="result-panel">Analyzing resume…</div>';try{const r=await api('/api/resume/analyze',{method:'POST',body:fd});$('#resumeResult').innerHTML=`<div class="result-panel"><div class="section-head"><h3>Resume review</h3><span class="chip">Heuristic score: ${r.score}/100</span></div><div class="chips">${r.skills_found.map(s=>`<span class="chip green">${esc(s)}</span>`).join('')||'<span class="chip gray">No recognized skills extracted</span>'}</div><div class="list" style="margin-top:12px">${Object.entries(r.sections).map(([k,v])=>`<div class="list-row"><b>${esc(k[0].toUpperCase()+k.slice(1))}</b><span class="row-end ${v?'result-good':'result-bad'}">${v===true?'Found':v===false?'Needs attention':v}</span></div>`).join('')}</div>${r.suggestions.map(s=>`<div class="feedback">${esc(s)}</div>`).join('')}<p class="muted small">${esc(r.note)}</p>${r.text_preview?`<details><summary class="small">View extracted text preview</summary><pre style="white-space:pre-wrap;font-size:10px">${esc(r.text_preview)}</pre></details>`:''}</div>`;toast('Resume review complete')}catch(e){$('#resumeResult').innerHTML=`<div class="result-panel result-bad">${esc(e.message)}</div>`}}
async function openCamera(target){try{if(state.stream)state.stream.getTracks().forEach(t=>t.stop());state.stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'user'},audio:target==='interview'});const box=$(target==='scan'?'#scanCamera':'#interviewCamera');box.innerHTML='<video autoplay playsinline muted></video>';const v=box.querySelector('video');v.srcObject=state.stream;state.camera=target;toast(target==='scan'?'Camera ready. Frame your document.':'Camera and microphone ready.');}catch(e){toast('Camera permission/device unavailable. Use localhost or HTTPS and allow permission.')}}
function captureScan(){const v=$('#scanCamera video');if(!v){toast('Open the camera first.');return}const c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0);state.scanData=c.toDataURL('image/png');$('#scanCamera').innerHTML='';$('#scanCamera').appendChild(c);c.style.width='100%';$('#ocrArea').innerHTML=`<button class="btn secondary" data-action="ocrScan">Extract text with OCR</button> <span class="small muted">Requires an internet connection to load the OCR engine first time.</span>`;toast('Document captured')}
function downloadScan(){if(!state.scanData){toast('Capture an image first.');return}const a=document.createElement('a');a.href=state.scanData;a.download='careerpilot-document-scan.png';a.click()}
async function ocrScan(){if(!state.scanData){toast('Capture an image first.');return}$('#ocrArea').innerHTML='<div class="feedback">Loading OCR engine and reading image…</div>';try{if(!window.Tesseract){await new Promise((resolve,reject)=>{const s=document.createElement('script');s.src='https://cdn.jsdelivr.net/npm/tesseract.js@5/dist/tesseract.min.js';s.onload=resolve;s.onerror=reject;document.head.appendChild(s)})}const r=await Tesseract.recognize(state.scanData,'eng');const txt=r.data.text||'';$('#ocrArea').innerHTML=`<div class="field"><label>Extracted text (review for OCR errors)</label><textarea id="ocrText" rows="7">${esc(txt)}</textarea></div><button class="btn secondary" data-action="downloadOcr" style="margin-top:10px">Download extracted text</button>`;toast('OCR completed')}catch(e){$('#ocrArea').innerHTML='<div class="feedback result-bad">OCR could not load. Check internet access and try again, or use a text-based PDF/DOCX.</div>'}}
function downloadOcr(){const blob=new Blob([$('#ocrText').value],{type:'text/plain'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='scanned-resume-text.txt';a.click();URL.revokeObjectURL(a.href)}
async function interview(){const d=await api('/api/interview-questions?role=Software%20Developer');$('#pageContent').innerHTML=`${intro('Mock interview studio','Choose a role, prepare with structured prompts, and practice out loud. Camera preview and local recording controls are provided; this is practice support, not automated emotion or honesty detection.')}<div class="two-col"><div class="card"><div class="section-head"><div><h2>Camera + microphone practice</h2><p>Camera permission is requested only when you press Open camera.</p></div><span class="list-icon">◉</span></div><div id="interviewCamera" class="camera-box"><div class="camera-placeholder"><span>◉</span>Your practice preview<br><small>Use a quiet, well-lit place.</small></div></div><div class="camera-actions">${btn('Open camera + mic','openInterview','secondary')}${btn('Start recording','startRecording')}${btn('Stop recording','stopRecording','ghost')}${btn('Download recording','downloadRecording','ghost')}</div><div id="recordStatus" class="small muted" style="margin-top:10px">Recording stays in this browser tab until you download it.</div><div class="field" style="margin-top:15px"><label>Practice notes / self-review</label><textarea id="interviewNotes" placeholder="What went well? What would you improve?" ></textarea></div>${btn('Save practice notes','saveInterview','secondary')}</div><div class="card"><div class="section-head"><div><h2>Question deck</h2><p>Pick the role you are preparing for.</p></div></div><div class="field"><label>Target role</label><select id="interviewRole"><option>Software Developer</option><option>Data Analyst</option><option>Machine Learning Engineer</option><option>Frontend Developer</option></select></div><div id="interviewQuestions" class="list" style="margin-top:12px">${d.questions.map((q,i)=>`<div class="list-row"><div class="list-icon">${i+1}</div><div><b>${esc(q)}</b><small>Speak for 60–120 seconds; give a specific example.</small></div></div>`).join('')}</div><p class="muted small">Tip: use STAR (Situation, Task, Action, Result) for behavioral questions.</p></div></div>`;$('#interviewRole').addEventListener('change',async e=>{const x=await api('/api/interview-questions?role='+encodeURIComponent(e.target.value));$('#interviewQuestions').innerHTML=x.questions.map((q,i)=>`<div class="list-row"><div class="list-icon">${i+1}</div><div><b>${esc(q)}</b><small>Speak for 60–120 seconds; give a specific example.</small></div></div>`).join('')})}
async function startRecording(){if(!state.stream){await openCamera('interview')}if(!state.stream)return;try{state.chunks=[];state.recorder=new MediaRecorder(state.stream);state.recorder.ondataavailable=e=>{if(e.data.size)state.chunks.push(e.data)};state.recorder.onstop=()=>{state.recordBlob=new Blob(state.chunks,{type:state.recorder.mimeType||'video/webm'});$('#recordStatus').textContent='Recording ready to download.'};state.recorder.start();state.interviewStart=Date.now();$('#recordStatus').textContent='Recording… speak clearly and look toward the camera.';toast('Recording started')}catch(e){toast('Recording is not supported by this browser')}}function stopRecording(){if(state.recorder&&state.recorder.state!=='inactive'){state.recorder.stop();toast('Recording stopped')}else toast('Start recording first')}function downloadRecording(){if(!state.recordBlob){toast('Record a practice first.');return}const a=document.createElement('a');a.href=URL.createObjectURL(state.recordBlob);a.download='careerpilot-mock-interview.webm';a.click();URL.revokeObjectURL(a.href)}async function saveInterview(){const role=$('#interviewRole').value,notes=$('#interviewNotes').value,duration_seconds=state.interviewStart?Math.round((Date.now()-state.interviewStart)/1000):0;await api('/api/interviews',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({role,notes,duration_seconds})});toast('Practice notes saved')}
async function roadmap() {
    const d = await api('/api/roadmap');

    const role = String(d.role || 'Explore careers').trim();
    const normalizedRole = role.toLowerCase();

    const careerProjects = [
        {
            match: ['data analyst'],
            projects: [
                {
                    title: 'Excel Sales Analysis',
                    description: 'Analyze sales data and identify trends.'
                },
                {
                    title: 'SQL Customer Analysis',
                    description: 'Use SQL queries to answer business questions.'
                },
                {
                    title: 'Data Analyst Capstone',
                    description: 'Create a dashboard and document your findings.'
                }
            ]
        },
        {
            match: ['data scientist'],
            projects: [
                {
                    title: 'Exploratory Data Analysis',
                    description: 'Explore a dataset and discover useful patterns.'
                },
                {
                    title: 'Predictive Modeling',
                    description: 'Train and evaluate a suitable machine learning model.'
                },
                {
                    title: 'Data Science Capstone',
                    description: 'Present your analysis, model and results.'
                }
            ]
        },
        {
            match: ['machine learning engineer', 'ml engineer'],
            projects: [
                {
                    title: 'ML Fundamentals',
                    description: 'Prepare data and train a basic ML model.'
                },
                {
                    title: 'Model Evaluation',
                    description: 'Compare model performance using suitable metrics.'
                },
                {
                    title: 'ML Deployment Project',
                    description: 'Package a trained model behind an API.'
                }
            ]
        },
        {
            match: ['ai engineer'],
            projects: [
                {
                    title: 'AI Fundamentals Project',
                    description: 'Build a small AI-powered application.'
                },
                {
                    title: 'AI Application',
                    description: 'Integrate an AI model into a practical workflow.'
                },
                {
                    title: 'AI Capstone',
                    description: 'Document, test and demonstrate your AI application.'
                }
            ]
        },
        {
            match: ['frontend developer'],
            projects: [
                {
                    title: 'Responsive Web Page',
                    description: 'Build a responsive page using HTML and CSS.'
                },
                {
                    title: 'Interactive Web App',
                    description: 'Use JavaScript to create interactive features.'
                },
                {
                    title: 'Frontend Portfolio',
                    description: 'Build and document a complete frontend project.'
                }
            ]
        },
        {
            match: ['backend developer'],
            projects: [
                {
                    title: 'REST API',
                    description: 'Create endpoints for a practical application.'
                },
                {
                    title: 'Database Application',
                    description: 'Connect an application to a database.'
                },
                {
                    title: 'Backend Capstone',
                    description: 'Build, test and document a backend service.'
                }
            ]
        },
        {
            match: ['software developer'],
            projects: [
                {
                    title: 'Programming Fundamentals',
                    description: 'Build a small application using your chosen language.'
                },
                {
                    title: 'Problem-Solving Project',
                    description: 'Create an application using suitable data structures.'
                },
                {
                    title: 'Software Development Capstone',
                    description: 'Build, test and document a complete application.'
                }
            ]
        },
        {
            match: ['graphic/ui designer', 'graphic designer', 'ui designer'],
            projects: [
                {
                    title: 'Design Fundamentals',
                    description: 'Create designs using typography and color principles.'
                },
                {
                    title: 'App UI Design',
                    description: 'Design a consistent set of application screens.'
                },
                {
                    title: 'Design Portfolio',
                    description: 'Present design decisions and a complete case study.'
                }
            ]
        },
        {
            match: ['teacher/educator', 'teacher', 'educator'],
            projects: [
                {
                    title: 'Lesson Plan',
                    description: 'Prepare a structured lesson for a chosen subject.'
                },
                {
                    title: 'Teaching Demonstration',
                    description: 'Create a short teaching presentation or demo.'
                },
                {
                    title: 'Educational Resource',
                    description: 'Develop learning material with practice questions.'
                }
            ]
        },
        {
            match: ['accountant/finance associate', 'accountant', 'finance'],
            projects: [
                {
                    title: 'Spreadsheet Analysis',
                    description: 'Organize and analyze sample financial records.'
                },
                {
                    title: 'Financial Report',
                    description: 'Prepare a report using sample financial data.'
                },
                {
                    title: 'Finance Capstone',
                    description: 'Present a documented financial analysis.'
                }
            ]
        },
        {
            match: ['healthcare professional', 'healthcare'],
            projects: [
                {
                    title: 'Healthcare Research',
                    description: 'Research a healthcare topic using reliable sources.'
                },
                {
                    title: 'Health Education Resource',
                    description: 'Create an evidence-based educational resource.'
                },
                {
                    title: 'Healthcare Case Study',
                    description: 'Present a documented educational case study.'
                }
            ]
        },
        {
            match: ['law/legal services', 'legal services', 'law'],
            projects: [
                {
                    title: 'Legal Research',
                    description: 'Research a legal topic using reliable sources.'
                },
                {
                    title: 'Case Analysis',
                    description: 'Prepare a structured case brief.'
                },
                {
                    title: 'Legal Writing Portfolio',
                    description: 'Organize research notes and legal writing samples.'
                }
            ]
        },
        {
            match: ['agriculture/environmental careers', 'agriculture', 'environmental'],
            projects: [
                {
                    title: 'Field Observation',
                    description: 'Document an agricultural or environmental issue.'
                },
                {
                    title: 'Data Collection Study',
                    description: 'Organize observations and summarize findings.'
                },
                {
                    title: 'Sustainability Project',
                    description: 'Propose a practical, evidence-based solution.'
                }
            ]
        },
        {
            match: ['business/marketing', 'marketing', 'business'],
            projects: [
                {
                    title: 'Market Research',
                    description: 'Study a target audience and summarize findings.'
                },
                {
                    title: 'Marketing Campaign',
                    description: 'Prepare a campaign for a sample product.'
                },
                {
                    title: 'Marketing Strategy',
                    description: 'Present a strategy with goals and evaluation metrics.'
                }
            ]
        }
    ];

    let selectedPlan = null;

    if (
        !normalizedRole ||
        normalizedRole.includes('explore careers') ||
        normalizedRole === 'undecided'
    ) {
        selectedPlan = {
            projects: [
                {
                    title: 'Interest Discovery',
                    description: 'Identify your interests, strengths and favourite subjects.'
                },
                {
                    title: 'Career Comparison',
                    description: 'Compare three careers, their skills and education requirements.'
                },
                {
                    title: 'Career Exploration Portfolio',
                    description: 'Document your findings and choose a career to explore further.'
                }
            ]
        };
    } else {
        selectedPlan = careerProjects.find(plan =>
            plan.match.some(match => normalizedRole.includes(match))
        );
    }

    if (!selectedPlan) {
        selectedPlan = {
            projects: [
                {
                    title: 'Career Fundamentals',
                    description: `Practise foundational skills relevant to ${role}.`
                },
                {
                    title: 'Practical Project',
                    description: `Complete a small project related to ${role}.`
                },
                {
                    title: 'Career Portfolio',
                    description: 'Document your work, learning and project results.'
                }
            ]
        };
    }

    $('#pageContent').innerHTML = `
        ${intro(
            'Your four-week starter roadmap',
            `A practical starter plan for ${esc(role)}. Adjust the pace to your class schedule; completing projects matters more than rushing through checklists.`
        )}

        <div class="two-col">
            <div class="card">
                <div class="section-head">
                    <div>
                        <h2>Learning plan</h2>
                        <p>Four focused weeks, from foundations to job readiness.</p>
                    </div>
                    <span class="chip">4 weeks</span>
                </div>

                ${d.weeks.map(w => `
                    <div class="step">
                        <div class="step-number">${w.week}</div>
                        <div>
                            <h3>Week ${w.week}: ${esc(w.title)}</h3>
                            <ul>
                                ${w.tasks.map(t => `<li>${esc(t)}</li>`).join('')}
                            </ul>
                        </div>
                    </div>
                `).join('')}
            </div>

            <div class="card">
                <h2>Suggested project portfolio</h2>

                <p class="muted small" style="line-height:1.7">
                    Projects selected for your career goal:
                    <strong>${esc(role)}</strong>.
                    Build them gradually and document what you learn.
                </p>

                <div class="list">
                    ${selectedPlan.projects.map((project, index) => `
                        <div class="list-row">
                            <div class="list-icon">
                                ${String(index + 1).padStart(2, '0')}
                            </div>
                            <div>
                                <b>${esc(project.title)}</b>
                                <small>${esc(project.description)}</small>
                            </div>
                        </div>
                    `).join('')}
                </div>

                <h2 style="margin-top:25px">Weekly routine</h2>

                <div class="feedback">
                    30 min learning · 30 min practice ·
                    30 min project work. Take one rest day if you need it.
                </div>

                ${btn('Practice questions', 'practice')}
                ${btn('Review career matches', 'career', 'secondary')}
            </div>
        </div>
    `;
}
function profile(){const p=state.profile||{};const all=['Python','Java','C++','JavaScript','HTML','CSS','React','SQL','MySQL','MongoDB','FastAPI','Flask','Django','Machine Learning','Deep Learning','Data Analysis','Pandas','NumPy','Matplotlib','Power BI','Excel','Git','GitHub','Docker','AWS','Communication','Problem Solving','Data Structures','Algorithms','Statistics','NLP','TensorFlow','PyTorch','REST API','Linux'];$('#pageContent').innerHTML=`${intro('Build your personal profile','Add your education and goals so CareerPilot can personalize resources and recommendations.')}<div class="card"><div class="profile-photo-row"><div id="profilePhotoPreview" class="profile-photo">${p.photo_data?`<img src="${p.photo_data}" alt="Profile photo">`:(esc((p.name||'S')[0]))}</div><div><b>Profile photo</b><p class="muted small">Choose a JPG, PNG or WebP image up to 2 MB.</p><input id="pPhoto" type="file" accept="image/png,image/jpeg,image/webp"></div></div><div class="form-grid"><div class="field"><label>Full name</label><input id="pName" value="${esc(p.name)}" placeholder="Your name"></div><div class="field"><label>Email</label><input id="pEmail" type="email" value="${esc(p.email)}" placeholder="you@example.com"></div><div class="field"><label>Education level</label><select id="pEduLevel">${['School','Higher Secondary (11–12)','Diploma','College / University','Graduate','Competitive exam aspirant','Other'].map(x=>`<option ${p.education_level===x?'selected':''}>${x}</option>`).join('')}</select></div><div class="field"><label>Class / Course / Degree</label><input id="pEducation" value="${esc(p.education)}" placeholder="e.g. Class 10, B.Com, B.Tech CSE"></div><div class="field"><label>Year / Class</label><input id="pYear" value="${esc(p.year)}" placeholder="e.g. Class 10 / 2nd Year"></div><div class="field"><label>Stream / Specialization</label><input id="pStream" value="${esc(p.stream)}" placeholder="Science, Commerce, Arts, AI/DS..."></div><div class="field"><label>School / College (optional)</label><input id="pInstitution" value="${esc(p.school_college)}" placeholder="Institution name"></div><div class="field"><label>Target career / goal</label><input id="pRole" value="${esc(p.target_role)}" placeholder="e.g. Teacher, Designer, Data Analyst"></div><div class="field"><label>Career interests</label><input id="pInterests" value="${esc(p.interests)}" placeholder="Subjects, hobbies, interests"></div><div class="field"><label>Preferred language</label><select id="pLanguage">${['English','Hindi','Hinglish'].map(x=>`<option ${p.preferred_language===x?'selected':''}>${x}</option>`).join('')}</select></div><div class="field full"><label>Goals (optional)</label><textarea id="pGoals" placeholder="What would you like to achieve?">${esc(p.goals||'')}</textarea></div><div class="field full"><label>Select skills you currently know</label><div class="chips">${all.map(s=>`<label class="chip ${p.skills?.includes(s.toLowerCase())?'green':'gray'}" style="cursor:pointer"><input type="checkbox" class="skillCheck" value="${s.toLowerCase()}" ${p.skills?.includes(s.toLowerCase())?'checked':''} style="margin-right:5px">${s}</label>`).join('')}</div><p class="muted small">Choose skills you know or have started practicing. These are optional for school students.</p></div></div><div style="display:flex;gap:10px;justify-content:flex-end;margin-top:20px"><button class="btn" id="saveProfileBtn">Save profile</button></div></div>`;$('#pPhoto').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;if(file.size>2*1024*1024){toast('Please choose an image smaller than 2 MB.');e.target.value='';return}const reader=new FileReader();reader.onload=()=>{state.pendingPhoto=reader.result;$('#profilePhotoPreview').innerHTML=`<img src="${reader.result}" alt="Profile photo preview">`};reader.readAsDataURL(file)});$('#saveProfileBtn').addEventListener('click',saveProfile)}
async function saveProfile(){const payload={name:$('#pName').value.trim()||'Student',email:$('#pEmail').value.trim(),education:$('#pEducation').value.trim(),year:$('#pYear').value.trim(),education_level:$('#pEduLevel').value,stream:$('#pStream').value.trim(),school_college:$('#pInstitution').value.trim(),goals:$('#pGoals').value.trim(),preferred_language:$('#pLanguage').value,interests:$('#pInterests').value.trim(),target_role:$('#pRole').value.trim()||'Explore careers',photo_data:state.pendingPhoto||state.profile?.photo_data||'',skills:[...document.querySelectorAll('.skillCheck:checked')].map(x=>x.value)};try{await api('/api/profile',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});await loadProfile();toast('Profile saved successfully');navigate('profile')}catch(e){toast(e.message)}}
async function studyHub(){const data=await api('/api/study-resources');$('#pageContent').innerHTML=`${intro('Study Hub','Find trusted learning resources from official education portals and established learning platforms. Check course eligibility, fees and exam dates on the provider website.')}<div class="card"><div class="toolbar"><label class="small muted">CATEGORY</label><select id="studyCategory">${['All','School','College','Technology','Competitive Exams','Career','All Fields'].map(x=>`<option>${x}</option>`).join('')}</select><input id="studySearch" placeholder="Search subject or resource..." style="flex:1;min-width:180px"><button class="btn" data-action="searchStudy">Search</button></div><div class="chips"><span class="chip green">Official sources prioritized</span><span class="chip gray">External links open in a new tab</span></div></div><div id="studyResults" class="resource-grid">${resourceCards(data.resources)}</div>`}
function resourceCards(items){return items.length?items.map(r=>`<article class="card resource-card"><span class="chip">${esc(r.category)}</span><h3>${esc(r.title)}</h3><p>${esc(r.description)}</p><small class="muted">${esc(r.type)}</small><div style="margin-top:16px"><a class="btn" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">Open resource ↗</a></div></article>`).join(''):'<div class="card">No resources found. Try another search or category.</div>'}
async function searchStudy(){const category=$('#studyCategory').value,q=$('#studySearch').value;const d=await api('/api/study-resources?category='+encodeURIComponent(category)+'&query='+encodeURIComponent(q));$('#studyResults').innerHTML=resourceCards(d.resources)}
function assistantPage(){const p=state.profile||{};$('#pageContent').innerHTML=`${intro('CareerPilot Assistant','Ask for help with study planning, subject choices, learning paths or career preparation. The built-in assistant provides guided suggestions; verify important eligibility details with official sources.')}<div class="two-col"><div class="card"><div class="assistant-welcome"><div class="assistant-icon">✧</div><div><h2 style="margin:0">Hello ${esc(p.name||'Student')}!</h2><p class="muted">What would you like help with today?</p></div></div><div class="chips assistant-prompts"><button class="chip" data-prompt="Make a simple weekly study plan">Study plan</button><button class="chip" data-prompt="Help me explore career options">Explore careers</button><button class="chip" data-prompt="How do I start learning programming?">Learn programming</button><button class="chip" data-prompt="How can I improve my resume and interview skills?">Resume & interview</button></div><div id="assistantChat" class="assistant-chat"><div class="chat-bubble bot">Tell me your question. I can help you plan studies, explore careers and find a sensible next step.</div></div><form id="assistantForm" class="assistant-form"><textarea id="assistantInput" rows="2" placeholder="Type your question here..." required></textarea><button class="btn" type="submit">Ask assistant →</button></form><p class="muted small">Don't enter passwords, private IDs or sensitive personal information.</p></div><div class="card"><h2>Personalized context</h2><div class="list-row"><div class="list-icon">🎓</div><div><b>Education</b><small>${esc(p.education||p.education_level||'Not added yet')}</small></div></div><div class="list-row"><div class="list-icon">◎</div><div><b>Career goal</b><small>${esc(p.target_role||'Explore careers')}</small></div></div><div class="list-row"><div class="list-icon">✦</div><div><b>Interests</b><small>${esc(p.interests||'Add interests in My Profile')}</small></div></div><p class="muted small" style="margin-top:18px">For the most useful guidance, complete your profile first. This built-in assistant uses guided responses and does not claim to replace a qualified teacher or counselor.</p>${btn('Update my profile','profile','secondary')}</div></div>`;$('#assistantForm').addEventListener('submit',askAssistant);document.querySelectorAll('[data-prompt]').forEach(b=>b.addEventListener('click',()=>{$('#assistantInput').value=b.dataset.prompt;$('#assistantInput').focus()}))}
async function askAssistant(e){e.preventDefault();const input=$('#assistantInput'),message=input.value.trim();if(!message)return;const chat=$('#assistantChat');chat.insertAdjacentHTML('beforeend',`<div class="chat-bubble user">${esc(message)}</div>`);input.value='';try{const d=await api('/api/assistant',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});chat.insertAdjacentHTML('beforeend',`<div class="chat-bubble bot">${esc(d.answer).replace(/\n/g,'<br>')}<small>${esc(d.disclaimer)}</small></div>`)}catch(err){chat.insertAdjacentHTML('beforeend',`<div class="chat-bubble bot">${esc(err.message)}</div>`)}chat.scrollTop=chat.scrollHeight}
document.addEventListener('click',async e=>{const n=e.target.closest('[data-page]');if(n){navigate(n.dataset.page);return}const a=e.target.closest('[data-action]');if(!a)return;const act=a.dataset.action;try{if(['dashboard','career','study','assistant','practice','resume','interview','roadmap','profile'].includes(act)){await navigate(act);return}if(act==='searchStudy')await searchStudy();if(act==='startQuiz')await startQuiz();if(act==='analyzeResume')await analyzeResume();if(act==='openScanCamera')await openCamera('scan');if(act==='captureScan')captureScan();if(act==='downloadScan')downloadScan();if(act==='ocrScan')await ocrScan();if(act==='downloadOcr')downloadOcr();if(act==='openInterview')await openCamera('interview');if(act==='startRecording')await startRecording();if(act==='stopRecording')stopRecording();if(act==='downloadRecording')downloadRecording();if(act==='saveInterview')await saveInterview()}catch(err){toast(err.message||'Something went wrong')}});
$('#profileShortcut').addEventListener('click',()=>navigate('profile'));$('#logoutBtn').addEventListener('click',async()=>{try{await api('/api/auth/logout',{method:'POST'});location.href='/login'}catch(e){toast(e.message)}});$('#refreshBtn').addEventListener('click',async()=>{await loadProfile();await navigate('dashboard');toast('Dashboard refreshed')});
(async()=>{try{await loadProfile();$('#dateLabel').textContent=new Date().toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric'}).toUpperCase();await navigate('dashboard')}catch(e){$('#pageContent').innerHTML=`<div class="card"><h2>Could not connect to the CareerPilot API</h2><p class="muted">Start the backend using the instructions in README.md, then refresh this page.</p><pre>${esc(e.message)}</pre></div>`}})();
