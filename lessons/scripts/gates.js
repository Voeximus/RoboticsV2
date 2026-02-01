/**
 * SENSEI Gate Handler
 * Manages gate submission, response capture, and localStorage persistence
 */

const GateState = {
    sessionId: null,
    lessonId: null,
    startedAt: null,
    gates: []
};

/**
 * Initialize gates system
 */
function initGates() {
    // Get lesson ID from body
    GateState.lessonId = document.body.dataset.lessonId;

    if (!GateState.lessonId) {
        console.error('No lesson ID found');
        return;
    }

    // Load existing data from localStorage
    loadFromLocalStorage();

    // If no session ID, generate one (new session)
    if (!GateState.sessionId) {
        GateState.sessionId = generateSessionId();
    }

    // If no start time, set it now
    if (!GateState.startedAt) {
        GateState.startedAt = new Date().toISOString();
    }

    // Always save to ensure session_id is persisted
    saveToLocalStorage();

    // Attach submit handlers to all gate submit buttons
    document.querySelectorAll('.gate-submit').forEach(btn => {
        btn.addEventListener('click', function() {
            // Find the phase section with data-gate-id (not the inner .gate div)
            const gateSection = this.closest('[data-gate-id]');
            if (gateSection) {
                const gateId = gateSection.dataset.gateId;
                submitGate(gateId);
            } else {
                console.error('Could not find gate section with data-gate-id');
            }
        });
    });

    console.log('Gates initialized for lesson:', GateState.lessonId);
}

/**
 * Generate a unique session ID
 */
function generateSessionId() {
    const now = new Date();
    const datePart = now.toISOString().slice(0, 10).replace(/-/g, '');
    const timePart = now.toTimeString().slice(0, 8).replace(/:/g, '');
    const random = Math.random().toString(36).substring(2, 6);
    return `session_${datePart}_${timePart}_${random}`;
}

/**
 * Load gate data from localStorage
 */
function loadFromLocalStorage() {
    const storageKey = `gates_${GateState.lessonId}`;
    const stored = localStorage.getItem(storageKey);

    if (stored) {
        try {
            const data = JSON.parse(stored);
            GateState.sessionId = data.session_id || null;
            GateState.startedAt = data.started_at || null;
            GateState.gates = data.gates || [];
        } catch (e) {
            console.warn('Could not parse stored gate data:', e);
            GateState.gates = [];
        }
    }
}

/**
 * Save gate data to localStorage
 */
function saveToLocalStorage() {
    const storageKey = `gates_${GateState.lessonId}`;
    const data = {
        session_id: GateState.sessionId,
        lesson_id: GateState.lessonId,
        started_at: GateState.startedAt,
        gates: GateState.gates
    };

    try {
        localStorage.setItem(storageKey, JSON.stringify(data));
    } catch (e) {
        console.error('Could not save to localStorage:', e);
    }
}

/**
 * Submit a gate response
 * @param {string} gateId - ID of gate being submitted
 */
function submitGate(gateId) {
    const gateSection = document.querySelector(`[data-gate-id="${gateId}"]`);
    if (!gateSection) {
        console.error('Gate not found:', gateId);
        return;
    }

    const gateType = gateSection.dataset.gateType || 'ARTICULATE';

    // Collect the response based on gate type
    const response = collectResponse(gateId, gateType);

    // Validate response is not empty
    if (!response || (typeof response === 'string' && response.trim() === '')) {
        console.warn('Empty response for gate:', gateId);
        // Could show user feedback here
        return;
    }

    // Find existing gate entry or create new one
    let gateEntry = GateState.gates.find(g => g.gate_id === gateId);

    if (gateEntry) {
        // Update existing entry (re-submission)
        gateEntry.response = response;
        gateEntry.attempts += 1;
        gateEntry.submitted_at = new Date().toISOString();
    } else {
        // Create new entry
        gateEntry = {
            gate_id: gateId,
            type: gateType,
            response: response,
            attempts: 1,
            submitted_at: new Date().toISOString()
        };
        GateState.gates.push(gateEntry);
    }

    // Save immediately to localStorage
    saveToLocalStorage();

    // Show acknowledgement message
    showAcknowledge(gateSection);

    // Mark gate as complete in lesson navigation
    if (typeof markGateComplete === 'function') {
        markGateComplete(gateId);
    }

    // Trigger server sync
    if (typeof syncToServer === 'function') {
        syncToServer();
    }

    console.log('Gate submitted:', gateId, 'Attempts:', gateEntry.attempts);
}

/**
 * Collect response based on gate type
 * @param {string} gateId - Gate ID
 * @param {string} gateType - Type of gate (ARTICULATE, TRANSFER, BREAK_IT, TRACE)
 * @returns {string|object} Response data
 */
function collectResponse(gateId, gateType) {
    const gateSection = document.querySelector(`[data-gate-id="${gateId}"]`);
    if (!gateSection) return null;

    switch (gateType.toUpperCase()) {
        case 'ARTICULATE':
        case 'TRANSFER':
        case 'BREAK_IT': {
            // Single textarea response
            const textarea = gateSection.querySelector('textarea');
            return textarea ? textarea.value.trim() : null;
        }

        case 'TRACE': {
            // Multi-step fields
            const steps = {};
            const stepInputs = gateSection.querySelectorAll('[id*="-step"]');

            stepInputs.forEach(input => {
                // Extract step number from ID (e.g., "response-gate_rm_01-step1")
                const match = input.id.match(/-step(\d+)$/);
                if (match) {
                    steps[`step${match[1]}`] = input.value.trim();
                }
            });

            // Return null if no steps collected
            return Object.keys(steps).length > 0 ? steps : null;
        }

        default:
            // Fallback: try to find any textarea
            const textarea = gateSection.querySelector('textarea');
            return textarea ? textarea.value.trim() : null;
    }
}

/**
 * Show acknowledgement message after submission
 * @param {HTMLElement} gateSection - Gate section element
 */
function showAcknowledge(gateSection) {
    const ackEl = gateSection.querySelector('.gate-acknowledge');
    if (ackEl) {
        ackEl.hidden = false;
    }

    // Disable submit button to prevent double-submission
    const submitBtn = gateSection.querySelector('.gate-submit');
    if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Submitted';
    }

    // Disable input fields
    gateSection.querySelectorAll('textarea, input[type="text"]').forEach(el => {
        el.disabled = true;
    });
}

/**
 * Get all gate data (for sync)
 * @returns {object} Complete gate data object
 */
function getGateData() {
    return {
        session_id: GateState.sessionId,
        lesson_id: GateState.lessonId,
        started_at: GateState.startedAt,
        gates: GateState.gates
    };
}

/**
 * Get specific gate response
 * @param {string} gateId - Gate ID
 * @returns {object|null} Gate entry or null
 */
function getGateResponse(gateId) {
    return GateState.gates.find(g => g.gate_id === gateId) || null;
}

/**
 * Check if a gate has been submitted
 * @param {string} gateId - Gate ID
 * @returns {boolean} True if gate has a response
 */
function isGateSubmitted(gateId) {
    const gate = GateState.gates.find(g => g.gate_id === gateId);
    return gate && gate.response;
}

/**
 * Clear all gate data for current lesson (use with caution)
 */
function clearGateData() {
    const storageKey = `gates_${GateState.lessonId}`;
    localStorage.removeItem(storageKey);
    GateState.gates = [];
    GateState.startedAt = null;
    console.log('Gate data cleared for:', GateState.lessonId);
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', initGates);

/**
 * Generate the Scientist Protocol message for lesson completion
 * This message triggers Claude to execute the full analysis and persist workflow
 * @returns {string} Formatted protocol message
 */
function generateProtocolMessage() {
    const lessonId = GateState.lessonId;
    const subTopicId = document.body.dataset.subTopicId || lessonId;
    const sessionId = GateState.sessionId;

    // Get list of gates from the page (for dimension listing)
    const gateElements = document.querySelectorAll('[data-gate-id]');
    const dimensions = [];

    gateElements.forEach(gate => {
        const metadata = gate.querySelector('.gate-metadata');
        if (metadata) {
            try {
                const meta = JSON.parse(metadata.textContent);
                if (meta.dimensions_tested) {
                    dimensions.push(...meta.dimensions_tested);
                }
            } catch (e) {
                // Ignore parse errors
            }
        }
    });

    // Remove duplicates
    const uniqueDimensions = [...new Set(dimensions)];

    // Build confirmation template
    const dimensionConfirm = uniqueDimensions
        .map(d => `${d}=___`)
        .join(', ');

    const message = `SCIENTIST PROTOCOL — LESSON COMPLETE

Concept: ${lessonId}
Sub-topic: ${subTopicId}
Session: ${sessionId}

BEFORE YOU RESPOND:
1. Read librarian/records/student.json (find session: ${sessionId})
2. Read lessons/${lessonId}/${subTopicId}.html (get gate rubrics from metadata)

EXECUTE:
1. Score each gate response against its rubric (0.0-1.0)
2. Update mastery.${lessonId}.dimensions with new scores
3. Mark sub_topics.${subTopicId} as completed with scores
4. If any dimension < 0.5 → create gap entry in gaps.active
5. Update state if needed (AVAILABLE→LEARNING→TESTING→OPERATIONAL)
6. Add scientist_notes and dimension_summary to the session

PERSIST & CONFIRM:
□ Dimensions: ${dimensionConfirm}
□ Gaps logged: ___ (none / gap IDs)
□ State: ___ → ___
□ student.json UPDATED: YES / NO`;

    return message;
}

/**
 * Complete lesson - copies protocol message to clipboard
 * Called when student clicks "Complete" in nav bar
 */
async function completeLesson() {
    const message = generateProtocolMessage();
    const navBtn = document.getElementById('btn-next');
    const feedback = document.getElementById('complete-feedback');

    try {
        await navigator.clipboard.writeText(message);

        // Update nav button
        if (navBtn) {
            navBtn.textContent = 'Copied!';
            navBtn.classList.add('copied');
            navBtn.disabled = true;
        }

        // Show feedback
        if (feedback) {
            feedback.innerHTML = 'Protocol copied. <strong>Paste to Claude.</strong>';
            feedback.style.color = 'var(--success)';
        }

        // Trigger final sync
        if (typeof markLessonComplete === 'function') {
            markLessonComplete();
        }

        console.log('Lesson complete - protocol message copied');
        return true;
    } catch (err) {
        console.error('Failed to copy:', err);

        // Fallback feedback
        if (feedback) {
            feedback.textContent = 'Copy failed. Try again or manually copy from console.';
            feedback.style.color = 'var(--accent-red)';
        }
        console.log('Protocol message:\n' + message);
        return false;
    }
}

// Export for other modules
if (typeof window !== 'undefined') {
    window.GateState = GateState;
    window.getGateData = getGateData;
    window.getGateResponse = getGateResponse;
    window.isGateSubmitted = isGateSubmitted;
    window.submitGate = submitGate;
    window.generateProtocolMessage = generateProtocolMessage;
    window.completeLesson = completeLesson;
}
