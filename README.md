# OrderFlow
## Development of an Intelligent E-Commerce Order Management and Workflow Validation System Using Finite Automata

### Branding
**OrderFlow** — *E-Commerce Order Management & Workflow Validation System*

---

## 📌 Executive Summary

Modern e-commerce platforms handle complex fulfillment lifecycles involving payments, vendor confirmation, warehouse picking, packing, dispatch, courier transit, and delivery. In traditional systems, state corruption, race conditions, or unauthorized API calls can lead to invalid workflow shortcuts (such as marking an unpaid order as delivered, or attempting to cancel an order already dispatched in transit).

**OrderFlow** solves this problem by using a formal **Deterministic Finite Automaton (DFA)** to govern and validate every order state transition. Any transition not strictly defined in the automaton's transition function $\delta$ is mathematically rejected, preventing invalid operations and recording workflow exceptions in an audit trail.

---

## 📐 Formal Finite Automaton (DFA) Model

The order lifecycle is formalized as a 5-tuple:

$$M = (Q, \Sigma, \delta, q_0, F)$$

### 1. Set of States ($Q$)
$$Q = \{\text{placed}, \text{payment\_verified}, \text{confirmed}, \text{processing}, \text{shipped}, \text{delivered}, \text{cancelled}\}$$
* $|Q| = 7$ states.

### 2. Alphabet / Transition Events ($\Sigma$)
$$\Sigma = \{\text{VERIFY\_PAYMENT}, \text{CONFIRM}, \text{START\_PROCESSING}, \text{SHIP}, \text{DELIVER}, \text{CANCEL}\}$$
* $|\Sigma| = 6$ formal input events.

### 3. Initial State ($q_0$)
$$q_0 = \text{placed}$$
Every order starts in the $\text{placed}$ state upon checkout.

### 4. Final / Accepting Terminal States ($F$)
$$F = \{\text{delivered}, \text{cancelled}\}$$
Once an order reaches an absorbing terminal state $q \in F$, its outgoing transition degree is 0:
$$\forall a \in \Sigma, \quad \delta(q, a) = \emptyset$$
Re-transitioning out of $\text{delivered}$ or $\text{cancelled}$ is strictly disallowed.

### 5. Transition Function ($\delta: Q \times \Sigma \to Q$)

| Current State $q$ | Event / Input $\sigma \in \Sigma$ | Next State $\delta(q, \sigma)$ | Business Logic / Validation Rule |
| :--- | :--- | :--- | :--- |
| `placed` | `VERIFY_PAYMENT` | `payment_verified` | Gateway captures and authenticates funds. |
| `placed` | `CANCEL` | `cancelled` | Customer or system aborts unpaid order. |
| `payment_verified` | `CONFIRM` | `confirmed` | Merchant verifies stock and allocates inventory. |
| `payment_verified` | `CANCEL` | `cancelled` | Cancellation allowed before warehouse processing begins. |
| `confirmed` | `START_PROCESSING` | `processing` | Warehouse begins picking, packaging, and barcode labeling. |
| `processing` | `SHIP` | `shipped` | Package handed over to logistics courier with tracking ID. |
| `shipped` | `DELIVER` | `delivered` | Courier confirms signature/delivery. Terminal state reached. |
| `delivered` | *Any input* | **REJECTED ($\emptyset$)** | Terminal state ($F$). Completed order cannot be re-opened. |
| `cancelled` | *Any input* | **REJECTED ($\emptyset$)** | Terminal state ($F$). Cancelled order cannot be altered. |

---

## 🚀 Key System Features

1. **User Authentication & Session Management**:
   - Secure registration, login, profile management, and password hashing using PBKDF2/SHA-256 (`werkzeug.security`).
   - Clean empty start: register your own account directly through the registration page.

2. **Product Catalog & Inventory**:
   - Browse products with pricing, stock indicators, and categories.
   - Admin CRUD: Add, edit, delete products and update stock levels.

3. **Order Placement & Automated Stock Deduction**:
   - Multi-item checkout with quantity validation.
   - Automatically decrements stock and initializes order in state $q_0 = \text{placed}$.

4. **Order Tracking & Deterministic Stepper**:
   - Real-time order progress timeline mapped to DFA states.
   - Direct tracking search by Order ID.

5. **Finite Automata Lifecycle Controller & Chaos Injection**:
   - **Valid Transitions**: Allows advancing orders through legal DFA states.
   - **Chaos Injection / Anomaly Testing**: Test illegal jumps (e.g. `placed` $\to$ `delivered` or `shipped` $\to$ `cancelled`).
   - The FA engine rejects illegal jumps with HTTP 400 and an explicit mathematical explanation.

6. **Workflow Exceptions Audit Trail**:
   - Every rejected transition is automatically logged to the `workflow_exceptions` table with order ID, attempted source, target, timestamp, and formal reason.

7. **Real-Time Analytics Dashboard**:
   - Key metrics: Total Orders, Delivered Orders, Workflow Exceptions, Fulfillment Success Rate, Total Revenue.
   - Status Distribution Doughnut Chart.
   - 6-Month Monthly Trends Bar Chart.
   - Valid vs. Exceptions Performance Comparison Chart.
   - Recent Activity Timeline.

8. **Sequence Playground (Language Acceptance)**:
   - Test multi-step strings $w = q_0 q_1 \dots q_n$ to verify whether $w \in L(M)$.

---

## 🗂 Project Structure

```
orderflow/
├── app.py                      # Flask Application entry point & route registration
├── automata.py                 # Formal Deterministic Finite Automaton (DFA) Engine
├── config.py                   # App configuration & environment settings
├── requirements.txt            # Python dependencies
├── database/
│   ├── db.py                   # Dual-engine DB layer (SQLite default + MySQL optional)
│   ├── orderflow.db            # Auto-seeded SQLite database
│   └── schema.sql              # SQL DDL definitions
├── routes/
│   ├── analytics.py            # Real-time statistics, trends, and distribution APIs
│   ├── auth.py                 # Registration, login, logout, and user session APIs
│   ├── orders.py               # Order creation, tracking, and FA transition updates
│   ├── products.py             # Product catalog CRUD APIs
│   ├── profile.py              # User profile & notification settings APIs
│   └── workflow.py             # DFA states, matrix, validation, and exceptions APIs
├── static/
│   ├── css/style.css           # Modern responsive design system
│   └── js/main.js              # Client-side routing, auth checks, notifications
└── templates/
    ├── index.html              # Landing page & system introduction
    ├── login.html              # User login with one-click demo credentials
    ├── register.html           # User registration
    ├── dashboard.html          # Overview dashboard with real-time stats
    ├── place_order.html        # Product order placement & checkout
    ├── my_orders.html          # Order management & FA lifecycle controller
    ├── track_order.html        # Order tracker with stepper & transition tools
    ├── product_management.html # Admin product inventory management
    ├── workflow.html           # DFA diagram, transition validator & exception audit
    ├── analytics.html          # Chart.js visual analytics & KPI metrics
    └── forgot_password.html    # Password reset simulation
```

---

## ⚙️ How to Run

### Prerequisites
- Python 3.10+ (Flask and Werkzeug installed)
- Database:
  - **Embedded SQLite (Default / Zero-Config)**: Starts immediately with clean empty database (`database/orderflow.db`). No setup required!
  - **MySQL (Optional)**: If you prefer MySQL, import `database/schema.sql` into MySQL and set environment variables:
    ```powershell
    $env:USE_MYSQL = "true"
    $env:MYSQL_HOST = "localhost"
    $env:MYSQL_USER = "root"
    $env:MYSQL_PASSWORD = ""
    $env:MYSQL_DB = "orderflow_db"
    ```

### Running the Application

```powershell
# Navigate to the project directory
cd C:\Users\Akhila\.gemini\antigravity\scratch\orderflow

# Start the Flask web application
python app.py
```

Open your browser at:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

### Clean Empty Database
As specified, the database initially contains zero records (no fake analytics, dummy products, or dummy orders).
1. Go to **Register** and create your account.
2. Log in with your email and password.
3. Go to **Product Management** and add your products.
4. Go to **Place Order** to create orders and watch all dashboard metrics, status histories, and charts update dynamically in real time!
5. Use **Workflow Validation** to validate order transitions according to the Finite Automaton rules.
