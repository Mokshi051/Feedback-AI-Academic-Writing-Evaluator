document.addEventListener('DOMContentLoaded', () => {
    const draftInput = document.getElementById('draft-input');
    const generateBtn = document.getElementById('generate-btn');
    const resultsCard = document.getElementById('results-card');
    const loadingIndicator = document.getElementById('loading-indicator');
    const feedbackContent = document.getElementById('feedback-content');
    const scoreFill = document.getElementById('score-fill');
    const scoreText = document.getElementById('score-text');
    const tabBtns = document.querySelectorAll('.tab-btn');
    const backBtn = document.getElementById('back-btn');
    const downloadBtn = document.getElementById('download-btn');
    // File upload elements
    const fileUpload = document.getElementById('file-upload');
    const fileStatus = document.getElementById('file-status');
    const fileStatusName = document.getElementById('file-status-name');
    const removeFileBtn = document.getElementById('remove-file-btn');

    // Option elements
    const citationStyle = document.getElementById('citation-style');
    const strictMode = document.getElementById('strict-mode');
    const strictModeLabel = document.getElementById('strict-mode-label');
    const rubricInput = document.getElementById('rubric-input');
    const textCounter = document.getElementById('text-counter');
    const engineToggle = document.getElementById('engine-toggle'); // "groq" or "local"

    // Sub-score elements
    const subScoresRow = document.getElementById('sub-scores-row');
    const scoreStructure = document.getElementById('score-structure');
    const scoreCitations = document.getElementById('score-citations');
    const scoreOriginality = document.getElementById('score-originality');

    // Live Word + Character Counter
    function updateCounter() {
        const text = draftInput.value;
        const charCount = text.length;
        const wordCount = text.trim() === '' ? 0 : text.trim().split(/\s+/).length;
        if (textCounter) {
            textCounter.textContent = `${wordCount} words · ${charCount} characters`;
        }
    }

    draftInput.addEventListener('input', updateCounter);

    // Toggle switch label helper
    if (strictMode && strictModeLabel) {
        strictMode.addEventListener('change', () => {
            strictModeLabel.textContent = strictMode.checked ? 'On' : 'Off';
        });
    }

    // Show/hide section tabs depending on whether a rubric is active
    function updateTabVisibility() {
        const hasRubric = rubricInput && rubricInput.value.trim().length > 0;
        tabBtns.forEach(btn => {
            const tab = btn.dataset.tab;
            if (hasRubric && tab !== 'all') {
                btn.style.display = 'none';
            } else {
                btn.style.display = '';
            }
        });

        // Show or hide the rubric mode badge on the results card
        const rubricBadge = document.getElementById('rubric-mode-badge');
        if (rubricBadge) rubricBadge.classList.toggle('hidden', !hasRubric);
    }

    if (rubricInput) {
        rubricInput.addEventListener('input', updateTabVisibility);
    }
    // Run once on load
    updateTabVisibility();

    let parsedFeedback = {
        structure: '',
        citations: '',
        originality: '',
        suggestions: ''
    };

    let uploadedImages = [];

    // Helper: Get score color scheme based on score value
    function getScoreColors(score) {
        if (score >= 90) {
            return {
                gradient: 'linear-gradient(90deg, #059669 0%, #10b981 100%)',
                glow: 'rgba(16, 185, 129, 0.4)',
                text: '#10b981'
            };
        } else if (score >= 70) {
            return {
                gradient: 'linear-gradient(90deg, #16a34a 0%, #4ade80 100%)',
                glow: 'rgba(74, 222, 128, 0.4)',
                text: '#4ade80'
            };
        } else if (score >= 50) {
            return {
                gradient: 'linear-gradient(90deg, #d97706 0%, #fbbf24 100%)',
                glow: 'rgba(251, 191, 36, 0.4)',
                text: '#fbbf24'
            };
        } else {
            return {
                gradient: 'linear-gradient(90deg, #dc2626 0%, #f87171 100%)',
                glow: 'rgba(248, 113, 113, 0.4)',
                text: '#f87171'
            };
        }
    }

    // Helper: Parse raw feedback markdown into structured sections
    function parseFeedback(markdown) {
        const sections = {
            structure: '',
            citations: '',
            originality: '',
            suggestions: ''
        };
        
        const lines = markdown.split('\n');
        let currentSection = null;
        
        for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed) continue;
            
            const lowerLine = trimmed.toLowerCase();
            if (lowerLine.includes('### structure')) {
                currentSection = 'structure';
            } else if (lowerLine.includes('### citations')) {
                currentSection = 'citations';
            } else if (lowerLine.includes('### originality')) {
                currentSection = 'originality';
            } else if (lowerLine.includes('### suggestions')) {
                currentSection = 'suggestions';
            } else if (currentSection) {
                sections[currentSection] += line + '\n';
            }
        }
        return sections;
    }

    // Helper: Convert a section's text (bullet points + optional ### headings) to HTML
    function sectionToHtml(text) {
        if (!text || !text.trim()) {
            return '<p class="no-feedback">No feedback generated for this section.</p>';
        }
        const lines = text.split('\n').map(l => l.trim()).filter(l => l);
        let html = '';
        let inList = false;

        for (const line of lines) {
            if (line.startsWith('###')) {
                if (inList) { html += '</ul>'; inList = false; }
                const heading = line.replace(/^###\s*/, '');
                html += `<h3>${heading}</h3>`;
            } else if (line.startsWith('-') || line.startsWith('*')) {
                if (!inList) { html += '<ul>'; inList = true; }
                const content = line.replace(/^[-*]\s*/, '');
                html += `<li>${content}</li>`;
            } else {
                if (inList) { html += '</ul>'; inList = false; }
                html += `<p>${line}</p>`;
            }
        }

        if (inList) html += '</ul>';
        return html;
    }

    // Render feedback based on active tab
    function renderTab(tabName) {
        const hasRubric = rubricInput && rubricInput.value.trim().length > 0;

        if (tabName === 'all') {
            if (hasRubric) {
                // In rubric mode: raw feedback already parsed into 'structure' as full text
                feedbackContent.innerHTML = sectionToHtml(parsedFeedback.structure);
            } else {
                let html = '';
                html += '<h3>🏗️ Structure</h3>' + sectionToHtml(parsedFeedback.structure);
                html += '<h3>📚 Citations</h3>' + sectionToHtml(parsedFeedback.citations);
                html += '<h3>💡 Originality</h3>' + sectionToHtml(parsedFeedback.originality);
                html += '<h3>🎯 Suggestions</h3>' + sectionToHtml(parsedFeedback.suggestions);
                feedbackContent.innerHTML = html;
            }
        } else {
            const icons = {
                structure: '🏗️',
                citations: '📚',
                originality: '💡',
                suggestions: '🎯'
            };
            const title = tabName.charAt(0).toUpperCase() + tabName.slice(1);
            const icon = icons[tabName] ? icons[tabName] + ' ' : '';
            feedbackContent.innerHTML = `<h3>${icon}${title}</h3>` + sectionToHtml(parsedFeedback[tabName]);
        }
    }

    // Tab Button Click Handler
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            renderTab(btn.dataset.tab);
        });
    });

    // Back Button Handler
    backBtn.addEventListener('click', () => {
        resultsCard.classList.add('hidden');
        document.querySelector('.app-container').classList.remove('has-results');
        document.querySelector('.workspace-card').scrollIntoView({ behavior: 'smooth' });
    });

    // File Upload Handler
    fileUpload.addEventListener('change', async () => {
        const file = fileUpload.files[0];
        if (!file) return;

        // Visual loading state for upload
        draftInput.disabled = true;
        draftInput.placeholder = `Uploading and parsing ${file.name}...`;
        draftInput.value = '';
        fileStatus.classList.add('hidden');

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/api/parse-file', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (data.error) {
                alert(`⚠️ Error parsing file: ${data.error}`);
                fileUpload.value = '';
                draftInput.placeholder = "Paste your essay, article, or thesis draft here (minimum 10 words)...";
                return;
            }

            // Populate text area with parsed text
            draftInput.value = data.text;
            updateCounter();
            
            // Calculate word count
            const wordCount = data.text.split(/\s+/).filter(Boolean).length;

            // Show status badge
            fileStatusName.innerText = `${data.filename} (${wordCount} words)`;
            fileStatus.classList.remove('hidden');

            // Handle images
            uploadedImages = data.images || [];
            const thumbnailsContainer = document.getElementById('image-thumbnails');
            if (thumbnailsContainer) {
                thumbnailsContainer.innerHTML = '';
                if (uploadedImages.length > 0) {
                    uploadedImages.forEach(imgSrc => {
                        const box = document.createElement('div');
                        box.classList.add('thumbnail-box');
                        const img = document.createElement('img');
                        img.src = imgSrc;
                        box.appendChild(img);
                        thumbnailsContainer.appendChild(box);
                    });
                    thumbnailsContainer.classList.remove('hidden');
                } else {
                    thumbnailsContainer.classList.add('hidden');
                }
            }

        } catch (err) {
            console.error(err);
            alert('⚠️ Failed to upload file. Please check if the server is running.');
            fileUpload.value = '';
            uploadedImages = [];
            const thumbnailsContainer = document.getElementById('image-thumbnails');
            if (thumbnailsContainer) {
                thumbnailsContainer.innerHTML = '';
                thumbnailsContainer.classList.add('hidden');
            }
        } finally {
            draftInput.disabled = false;
            draftInput.placeholder = "Paste your essay, article, or thesis draft here (minimum 10 words)...";
        }
    });

    // Remove File Handler
    removeFileBtn.addEventListener('click', () => {
        fileUpload.value = '';
        draftInput.value = '';
        updateCounter();
        fileStatus.classList.add('hidden');
        uploadedImages = [];
        const thumbnailsContainer = document.getElementById('image-thumbnails');
        if (thumbnailsContainer) {
            thumbnailsContainer.innerHTML = '';
            thumbnailsContainer.classList.add('hidden');
        }
    });

    // Generate Feedback Click Handler
    generateBtn.addEventListener('click', async () => {
        const text = draftInput.value.trim();
        
        if (text.length < 10) {
            alert('Please enter a draft containing at least 10 words.');
            return;
        }

        // Show Results Card & Loading Indicator
        resultsCard.classList.remove('hidden');
        document.querySelector('.app-container').classList.add('has-results');
        loadingIndicator.classList.remove('hidden');
        feedbackContent.innerHTML = '';
        scoreFill.style.width = '0%';
        scoreText.innerText = '0%';
        // Reset sub-scores
        if (subScoresRow) subScoresRow.classList.add('hidden');
        if (scoreStructure) scoreStructure.textContent = '—';
        if (scoreCitations) scoreCitations.textContent = '—';
        if (scoreOriginality) scoreOriginality.textContent = '—';
        
        // Scroll to results card only if stacked (mobile/tablet)
        if (window.innerWidth < 1024) {
            resultsCard.scrollIntoView({ behavior: 'smooth' });
        }

        try {
            const response = await fetch('/api/feedback', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    draft: text,
                    images: uploadedImages,
                    citation_style: citationStyle ? citationStyle.value : 'auto',
                    strict_mode: strictMode ? strictMode.checked : false,
                    rubric: rubricInput ? rubricInput.value.trim() : '',
                    engine: engineToggle ? engineToggle.value : 'groq'
                })
            });

            const data = await response.json();
            
            if (data.error) {
                feedbackContent.innerHTML = `<p class="error-msg">⚠️ ${data.error}</p>`;
                loadingIndicator.classList.add('hidden');
                return;
            }

            // Parse response
            parsedFeedback = parseFeedback(data.feedback);
            
            // If all sections are empty, the model might not have formatted with expected headers.
            // In that case, dump the raw feedback into the 'Structure' section.
            const hasParsedContent = Object.values(parsedFeedback).some(v => v.trim().length > 0);
            if (!hasParsedContent) {
                parsedFeedback.structure = data.feedback;
            }

            // Animate Score with dynamic color
            setTimeout(() => {
                const score = data.score;
                const colors = getScoreColors(score);
                scoreFill.style.width = `${score}%`;
                scoreFill.style.background = colors.gradient;
                scoreFill.style.boxShadow = `0 0 10px ${colors.glow}`;
                scoreText.innerText = `${score}%`;
                scoreText.style.color = colors.text;

                // Populate sub-scores (only in standard mode, not rubric mode)
                const hasRubric = rubricInput && rubricInput.value.trim().length > 0;
                const ss = data.sub_scores;
                if (!hasRubric && ss && subScoresRow) {
                    if (scoreStructure)   scoreStructure.textContent   = ss.structure   != null ? ss.structure   : '—';
                    if (scoreCitations)   scoreCitations.textContent   = ss.citations   != null ? ss.citations   : '—';
                    if (scoreOriginality) scoreOriginality.textContent = ss.originality != null ? ss.originality : '—';
                    subScoresRow.classList.remove('hidden');
                }
            }, 100);

            // Render default active tab (All)
            tabBtns.forEach(b => b.classList.remove('active'));
            document.querySelector('[data-tab="all"]').classList.add('active');
            renderTab('all');
            downloadBtn.classList.remove('hidden');

        } catch (err) {
            console.error(err);
            feedbackContent.innerHTML = `<p class="error-msg">⚠️ Failed to connect to server. Please ensure the server is running.</p>`;
        } finally {
            loadingIndicator.classList.add('hidden');
        }
    });
    downloadBtn.addEventListener('click', () => {
        const { jsPDF } = window.jspdf;
        const doc = new jsPDF();
        const score = scoreText.innerText;
        const date = new Date().toLocaleDateString();
        const margin = 15;
        let y = 20;

        // Title
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(18);
        doc.text('Writing Feedback Report', margin, y);
        y += 8;

        // Divider line
        doc.setDrawColor(180);
        doc.line(margin, y, 195, y);
        y += 8;

       // Date & Score
       doc.setFont('helvetica', 'normal');
       doc.setFontSize(11);
       doc.text(`Date: ${date}`, margin, y); y += 6;
       doc.setFont('helvetica', 'bold');
       doc.text(`Overall Score: ${score}`, margin, y); y += 10;

       // Sections
       const sections = ['Structure', 'Citations', 'Originality', 'Suggestions'];
       sections.forEach(s => {
        const key = s.toLowerCase();
        const content = parsedFeedback[key];
        if (!content || !content.trim()) return;

        // Section heading
        doc.setFont('helvetica', 'bold');
        doc.setFontSize(13);
        doc.setTextColor(80, 80, 200);
        doc.text(s, margin, y); y += 6;
        doc.setTextColor(0);

        // Bullet points
        doc.setFont('helvetica', 'normal');
        doc.setFontSize(10);
        const lines = content.split('\n').map(l => l.trim()).filter(l => l.startsWith('-') && !l.startsWith('---') && !l.startsWith('##'));
        lines.forEach(line => {
            const text = '• ' + line.replace(/^-\s*/, '');
            const wrapped = doc.splitTextToSize(text, 175);
            if (y + wrapped.length * 5 > 280) { doc.addPage(); y = 20; }
            doc.text(wrapped, margin + 3, y);
            y += wrapped.length * 5 + 2;
            });
        y += 5;
        });
    doc.save('feedback_report.pdf');
});
});
