"""
OrderFlow - Finite Automata (DFA) Engine for Order Workflow Validation
Formal 5-Tuple Model: M = (Q, Sigma, delta, q0, F)
"""

class OrderWorkflowFA:
    # Q: Finite set of states
    STATES = {
        'placed': {
            'label': 'Order Placed',
            'description': 'Customer has placed the order; awaiting payment verification.',
            'is_initial': True,
            'is_terminal': False,
            'icon': '📋',
            'badge_color': '#6366F1'
        },
        'payment_verified': {
            'label': 'Payment Verified',
            'description': 'Payment gateway has confirmed successful transaction.',
            'is_initial': False,
            'is_terminal': False,
            'icon': '💳',
            'badge_color': '#3B82F6'
        },
        'confirmed': {
            'label': 'Order Confirmed',
            'description': 'Merchant verified stock availability and locked inventory.',
            'is_initial': False,
            'is_terminal': False,
            'icon': '✔',
            'badge_color': '#0EA5E9'
        },
        'processing': {
            'label': 'Processing & Packing',
            'description': 'Warehouse team is picking, packaging, and labeling items.',
            'is_initial': False,
            'is_terminal': False,
            'icon': '⚙️',
            'badge_color': '#EAB308'
        },
        'shipped': {
            'label': 'Shipped / In Transit',
            'description': 'Package handed to logistics carrier and in transit.',
            'is_initial': False,
            'is_terminal': False,
            'icon': '🚚',
            'badge_color': '#8B5CF6'
        },
        'delivered': {
            'label': 'Delivered',
            'description': 'Order successfully delivered to customer destination.',
            'is_initial': False,
            'is_terminal': True,
            'icon': '🏠',
            'badge_color': '#22C55E'
        },
        'cancelled': {
            'label': 'Cancelled',
            'description': 'Order was cancelled before fulfillment dispatch.',
            'is_initial': False,
            'is_terminal': True,
            'icon': '✕',
            'badge_color': '#EF4444'
        }
    }

    # q0: Initial state
    INITIAL_STATE = 'placed'

    # F: Set of accepting / terminal states
    FINAL_STATES = {'delivered', 'cancelled'}

    # Sigma: Alphabet of valid transition events
    ALPHABET = {
        'VERIFY_PAYMENT': 'Payment successfully authenticated and captured',
        'CONFIRM': 'Merchant accepts order and reserves inventory',
        'START_PROCESSING': 'Warehouse begins pick and pack process',
        'SHIP': 'Logistics courier receives and scans parcel',
        'DELIVER': 'Customer receives and signs for delivery',
        'CANCEL': 'Order cancelled prior to warehouse dispatch'
    }

    # delta: Transition Function: Q x Sigma -> Q
    # Represented as mapping: from_state -> { event: to_state }
    TRANSITION_FUNCTION = {
        'placed': {
            'VERIFY_PAYMENT': 'payment_verified',
            'CANCEL': 'cancelled'
        },
        'payment_verified': {
            'CONFIRM': 'confirmed',
            'CANCEL': 'cancelled'
        },
        'confirmed': {
            'START_PROCESSING': 'processing'
        },
        'processing': {
            'SHIP': 'shipped'
        },
        'shipped': {
            'DELIVER': 'delivered'
        },
        'delivered': {},
        'cancelled': {}
    }

    # Direct allowed state transitions: from_state -> [to_states]
    STATE_TRANSITIONS = {
        from_s: list(events.values())
        for from_s, events in TRANSITION_FUNCTION.items()
    }

    @classmethod
    def get_event_for_transition(cls, from_state: str, to_state: str) -> str:
        """Find the event triggering transition from from_state to to_state"""
        events = cls.TRANSITION_FUNCTION.get(from_state, {})
        for event, next_state in events.items():
            if next_state == to_state:
                return event
        return None

    @classmethod
    def validate_transition(cls, from_state: str, to_state: str):
        """
        Validates transition under the DFA delta function.
        Returns: (is_valid: bool, error_code: str, message: str, event: str)
        """
        from_state = (from_state or '').strip().lower()
        to_state = (to_state or '').strip().lower()

        if not from_state or not to_state:
            return False, 'MISSING_STATE', 'Both source state (from_state) and destination state (to_state) are required.', None

        if from_state not in cls.STATES:
            return False, 'UNKNOWN_SOURCE_STATE', f"Unknown source state: '{from_state}' is not in Q.", None

        if to_state not in cls.STATES:
            return False, 'UNKNOWN_TARGET_STATE', f"Unknown destination state: '{to_state}' is not in Q.", None

        # Check self-transition
        if from_state == to_state:
            return False, 'NOOP_TRANSITION', f"State '{from_state}' is already active. Idempotent self-transitions are disallowed in this workflow.", None

        # Check terminal state
        if from_state in cls.FINAL_STATES:
            return False, 'TERMINAL_STATE_VIOLATION', (
                f"State '{from_state}' is an absorbing terminal state (q ∈ F). "
                f"No outgoing transitions are permitted once an order reaches '{from_state}'."
            ), None

        allowed = cls.STATE_TRANSITIONS.get(from_state, [])
        if to_state in allowed:
            event = cls.get_event_for_transition(from_state, to_state)
            return True, 'VALID_TRANSITION', (
                f"Valid FA transition: δ({from_state}, {event}) = {to_state} is accepted by the automaton."
            ), event

        # Formulate rich formal rejection reason
        allowed_names = [f"'{s}'" for s in allowed]
        allowed_str = ', '.join(allowed_names) if allowed_names else 'None (terminal)'

        if to_state == 'cancelled':
            reason = (
                f"FA Transition Violation: Cancellation is restricted. "
                f"Orders can only be cancelled from 'placed' or 'payment_verified'. "
                f"Current state is '{from_state}', which has already progressed past the cancellation window."
            )
        elif to_state == 'delivered':
            reason = (
                f"FA Skip Violation: Direct jump from '{from_state}' to 'delivered' violates the deterministic order pipeline. "
                f"The order must strictly traverse the fulfillment lifecycle: processing → shipped → delivered."
            )
        else:
            reason = (
                f"FA Transition Violation: Transition δ({from_state}, → {to_state}) is undefined. "
                f"Allowed transitions from '{from_state}' are: [{allowed_str}]."
            )

        return False, 'UNDEFINED_TRANSITION', reason, None

    @classmethod
    def validate_sequence(cls, states: list):
        """
        Validates an entire sequence of states from initial state.
        Returns: {
            'accepted': bool,
            'steps': list of evaluated transitions,
            'final_state': str,
            'is_accepting_state': bool,
            'violation_index': int or None,
            'error_message': str or None
        }
        """
        if not states:
            return {
                'accepted': False,
                'steps': [],
                'final_state': None,
                'is_accepting_state': False,
                'violation_index': None,
                'error_message': 'Sequence is empty.'
            }

        first = states[0].strip().lower()
        if first != cls.INITIAL_STATE:
            return {
                'accepted': False,
                'steps': [],
                'final_state': first,
                'is_accepting_state': first in cls.FINAL_STATES,
                'violation_index': 0,
                'error_message': f"Sequence must start at initial state q0 = '{cls.INITIAL_STATE}', but started at '{first}'."
            }

        steps = []
        for i in range(len(states) - 1):
            curr_s = states[i].strip().lower()
            next_s = states[i + 1].strip().lower()
            is_valid, code, msg, event = cls.validate_transition(curr_s, next_s)
            steps.append({
                'from_state': curr_s,
                'to_state': next_s,
                'valid': is_valid,
                'event': event,
                'message': msg
            })
            if not is_valid:
                return {
                    'accepted': False,
                    'steps': steps,
                    'final_state': curr_s,
                    'is_accepting_state': curr_s in cls.FINAL_STATES,
                    'violation_index': i + 1,
                    'error_message': f"Step {i+1} rejected: {msg}"
                }

        final_s = states[-1].strip().lower()
        is_terminal = final_s in cls.FINAL_STATES
        return {
            'accepted': True,
            'steps': steps,
            'final_state': final_s,
            'is_accepting_state': is_terminal,
            'violation_index': None,
            'error_message': None
        }

    @classmethod
    def get_specification(cls):
        """Full formal 5-tuple specification for UI documentation"""
        return {
            'name': 'OrderFlow Finite Automaton',
            'formal_definition': 'M = (Q, Σ, δ, q0, F)',
            'initial_state': cls.INITIAL_STATE,
            'final_states': list(cls.FINAL_STATES),
            'states': cls.STATES,
            'alphabet': cls.ALPHABET,
            'transitions': cls.STATE_TRANSITIONS,
            'transition_function': cls.TRANSITION_FUNCTION
        }
