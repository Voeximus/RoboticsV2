/**
 * SENSEI Lesson Navigation
 * Handles stepped phase navigation with gate blocking
 */

const LessonState = {
    currentPhase: 0,
    phases: [],
    gatesCompleted: {},
    lessonId: null
};

/**
 * Initialize lesson on page load
 */
function initLesson() {
    // Get lesson ID from body data attribute
    const body = document.body;
    LessonState.lessonId = body.dataset.lessonId;

    if (!LessonState.lessonId) {
        console.error('No lesson ID found on body element');
        return;
    }

    // Collect all phase elements
    LessonState.phases = Array.from(document.querySelectorAll('.phase'));

    if (LessonState.phases.length === 0) {
        console.error('No phases found in lesson');
        return;
    }

    // Initialize gates from localStorage (in case of page refresh)
    loadGateState();

    // Render KaTeX math
    renderMath();

    // Show first phase
    showPhase(0);

    // Attach navigation handlers
    const btnNext = document.getElementById('btn-next');
    const btnBack = document.getElementById('btn-back');

    if (btnNext) {
        btnNext.addEventListener('click', nextPhase);
    }

    if (btnBack) {
        btnBack.addEventListener('click', prevPhase);
    }

    console.log(`Lesson initialized: ${LessonState.lessonId} with ${LessonState.phases.length} phases`);
}

/**
 * Render all KaTeX math elements
 * Finds all elements with class="math" and renders LaTeX content
 */
function renderMath() {
    if (typeof katex === 'undefined') {
        console.warn('KaTeX not loaded - math will not render');
        return;
    }

    const mathElements = document.querySelectorAll('.math');
    mathElements.forEach(el => {
        try {
            const latex = el.textContent;
            katex.render(latex, el, {
                throwOnError: false,
                displayMode: el.closest('.math-block') !== null
            });
        } catch (e) {
            console.warn('KaTeX render error:', e);
        }
    });

    console.log(`Rendered ${mathElements.length} math elements`);
}

/**
 * Load gate completion state from localStorage
 */
function loadGateState() {
    const storageKey = `gates_${LessonState.lessonId}`;
    const stored = localStorage.getItem(storageKey);

    if (stored) {
        try {
            const data = JSON.parse(stored);
            // Mark gates as completed if they have responses
            if (data.gates && Array.isArray(data.gates)) {
                data.gates.forEach(gate => {
                    if (gate.response) {
                        LessonState.gatesCompleted[gate.gate_id] = true;
                    }
                });
            }
        } catch (e) {
            console.warn('Could not parse stored gate data:', e);
        }
    }
}

/**
 * Show a specific phase by index
 * @param {number} index - Phase index to show
 */
function showPhase(index) {
    // Bounds check
    if (index < 0 || index >= LessonState.phases.length) {
        return;
    }

    // Hide all phases
    LessonState.phases.forEach(phase => {
        phase.classList.remove('active');
    });

    // Show target phase
    const targetPhase = LessonState.phases[index];
    targetPhase.classList.add('active');
    LessonState.currentPhase = index;

    // Update header
    const phaseName = targetPhase.dataset.phase || 'LESSON';
    updateHeader(phaseName);

    // Update navigation buttons
    updateNav();

    // Scroll to top of phase
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

/**
 * Navigate to next phase (if allowed)
 */
function nextPhase() {
    const currentPhaseEl = LessonState.phases[LessonState.currentPhase];

    // Check if current phase is a gate that hasn't been completed
    if (isGatePhase(currentPhaseEl)) {
        const gateId = currentPhaseEl.dataset.gateId;
        if (!LessonState.gatesCompleted[gateId]) {
            // Gate not completed - don't advance
            console.log('Gate not completed:', gateId);
            return;
        }
    }

    // Check if we're on the last phase (COMPLETE phase)
    if (LessonState.currentPhase >= LessonState.phases.length - 1) {
        // Trigger lesson complete - copies protocol to clipboard
        if (typeof completeLesson === 'function') {
            completeLesson();
        }
        return;
    }

    // Advance to next phase
    showPhase(LessonState.currentPhase + 1);
}

/**
 * Navigate to previous phase
 */
function prevPhase() {
    if (LessonState.currentPhase > 0) {
        showPhase(LessonState.currentPhase - 1);
    }
}

/**
 * Update navigation button states
 */
function updateNav() {
    const btnNext = document.getElementById('btn-next');
    const btnBack = document.getElementById('btn-back');
    const currentPhaseEl = LessonState.phases[LessonState.currentPhase];

    // Back button: disabled on first phase
    if (btnBack) {
        btnBack.disabled = (LessonState.currentPhase === 0);
    }

    // Next button: disabled if current phase is incomplete gate
    if (btnNext) {
        let nextDisabled = false;

        if (isGatePhase(currentPhaseEl)) {
            const gateId = currentPhaseEl.dataset.gateId;
            nextDisabled = !LessonState.gatesCompleted[gateId];
        }

        btnNext.disabled = nextDisabled;

        // Update button text for last phase
        if (LessonState.currentPhase === LessonState.phases.length - 1) {
            btnNext.textContent = 'Complete';
        } else {
            btnNext.textContent = 'Next';
        }
    }
}

/**
 * Update phase indicator in header
 * @param {string} phaseName - Name of current phase
 */
function updateHeader(phaseName) {
    const phaseNameEl = document.querySelector('.phase-name');
    if (phaseNameEl) {
        // Format phase name: "gate-1" -> "GATE 1", "mechanism" -> "MECHANISM"
        const formatted = phaseName
            .replace(/-/g, ' ')
            .toUpperCase();
        phaseNameEl.textContent = formatted;
    }

    // Update status bar if present
    const phaseStatus = document.querySelector('.status-value[data-type="phase"]');
    if (phaseStatus) {
        phaseStatus.textContent = `${String(LessonState.currentPhase + 1).padStart(2, '0')} / ${String(LessonState.phases.length).padStart(2, '0')}`;
    }

    // Update progress if present
    const progressStatus = document.querySelector('.status-value[data-type="progress"]');
    if (progressStatus) {
        const percent = Math.round(((LessonState.currentPhase + 1) / LessonState.phases.length) * 100);
        progressStatus.textContent = `${percent}%`;
    }
}

/**
 * Check if a phase element is a gate
 * @param {HTMLElement} phase - Phase element to check
 * @returns {boolean} True if phase is a gate
 */
function isGatePhase(phase) {
    return phase.hasAttribute('data-gate-id');
}

/**
 * Mark a gate as completed (called by gates.js)
 * @param {string} gateId - ID of completed gate
 */
function markGateComplete(gateId) {
    LessonState.gatesCompleted[gateId] = true;
    updateNav();
    console.log('Gate completed:', gateId);
}

/**
 * Get current lesson state (for debugging/sync)
 * @returns {object} Current lesson state
 */
function getLessonState() {
    return {
        lessonId: LessonState.lessonId,
        currentPhase: LessonState.currentPhase,
        totalPhases: LessonState.phases.length,
        gatesCompleted: { ...LessonState.gatesCompleted }
    };
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', initLesson);

// Export for other modules
if (typeof window !== 'undefined') {
    window.LessonState = LessonState;
    window.markGateComplete = markGateComplete;
    window.getLessonState = getLessonState;
}
