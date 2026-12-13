<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0d1117,50:161b22,100:58a6ff&height=190&section=header&text=Varun%20Dixit&fontSize=44&fontColor=ffffff&fontAlignY=38&desc=Backend%20%26%20Distributed%20Systems%20%7C%20IIIT%20Bhopal&descSize=16&descAlignY=58" width="100%" alt="Varun Dixit Header" />

<a href="https://git.io/typing-svg">
  <img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=20&duration=2600&pause=900&color=58A6FF&center=true&vCenter=true&width=460&lines=Backend+Engineer;Distributed+Systems;Competitive+Programmer;Open+to+SDE+Internships" alt="Typing SVG" />
</a>

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](<LINKEDIN_URL>)
[![Email](https://img.shields.io/badge/Email-58A6FF?style=for-the-badge&logo=gmail&logoColor=white)](mailto:varunn.dixitt@gmail.com)
[![Portfolio](https://img.shields.io/badge/Portfolio-161B22?style=for-the-badge&logo=googlechrome&logoColor=58A6FF)](<PORTFOLIO_URL>)
[![LeetCode](https://img.shields.io/badge/LeetCode-161B22?style=for-the-badge&logo=leetcode&logoColor=58A6FF)](<LEETCODE_URL>)
[![Codeforces](https://img.shields.io/badge/Codeforces-161B22?style=for-the-badge&logo=codeforces&logoColor=58A6FF)](<CODEFORCES_URL>)

</div>

---

## 👨‍💻 About

```js
const varun = {
  role: "Backend & Full-Stack Engineer",
  education: "B.Tech IT @ IIIT Bhopal (2024-2028)",
  currently: [
    "Building FlyDecode3D (FastAPI, WebSockets, Next.js)",
    "Practicing system design & DSA for SDE internships",
  ],
  strengths: [
    "Backend systems & concurrency control",
    "Distributed systems fundamentals",
    "DSA & competitive programming (1,000+ problems)",
  ],
  learning: ["Go services", "Crash recovery & storage internals", "Observability"],
  openTo: "SDE internships, Jan-Jun 2027 / Summer 2027",
};
```

---

## 💼 Experience

<table width="100%">
  <tr>
    <td width="50%" valign="top">
      <b>Software Engineer Intern · Beyond Innovation</b><br/>
      <sub>Noida, India · May 2026 – Jul 2026</sub>
      <ul>
        <li>Shipped React.js and Next.js client workflows backed by REST APIs across <code>&lt;ADD_REAL_METRIC&gt;</code> multi-step views.</li>
        <li>Partnered with backend engineers on production data sync, catching defects in code reviews and cutting sync errors by <code>&lt;ADD_REAL_METRIC&gt;</code>.</li>
        <li>Profiled production API bottlenecks and merged targeted PRs reducing response times by <code>&lt;ADD_REAL_METRIC&gt;</code>.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <b>Event Executive · Codame-CP (DSA Club, IIIT Bhopal)</b><br/>
      <sub>Bhopal, India · Oct 2025 – Sep 2026</sub>
      <ul>
        <li>Organized 5+ technical and cultural events in a 4-member team for 100+ participants each.</li>
        <li>Co-organized a campus technical seminar for 500+ students, managing speaker coordination and scheduling.</li>
        <li>Led outreach with GeeksforGeeks across 10+ institutions, driving 1,000+ nationwide contest registrations.</li>
      </ul>
    </td>
  </tr>
</table>

---

## 🚀 Featured Projects

<table width="100%">
  <tr>
    <td width="50%" valign="top">
      <b><a href="https://github.com/varun-2122/flashcart">FlashCart</a></b><br/><br/>
      <b>Problem:</b> Flash-sale checkouts risk stock overselling and slow synchronous request handling under load.<br/>
      <b>Approach:</b> Built Clean Architecture / DDD Go backend with PostgreSQL <code>pgxpool</code> optimistic version locking, Unit of Work DB transactions, Redis carts, and goroutine worker pools.<br/>
      <b>Result:</b> Zero overselling under concurrent checkout tests (<code>&lt;ADD_REAL_METRIC&gt;</code> throughput / p99 latency).<br/><br/>
      <code>Go</code> <code>PostgreSQL</code> <code>Redis</code> <code>Docker</code> <code>Prometheus</code><br/><br/>
      <a href="https://flashcart-api-bob1.onrender.com">Live API</a> · <a href="https://github.com/varun-2122/flashcart#-1-system-architecture-block-diagram">Architecture</a>
    </td>
    <td width="50%" valign="top">
      <b><a href="https://github.com/varun-2122/EventFlow">EventFlow</a></b><br/><br/>
      <b>Problem:</b> Concurrent seat bookings race to double-book inventory and leave abandoned pending holds locked.<br/>
      <b>Approach:</b> Enforced optimistic concurrency (<code>version</code> checks on seat <code>UPDATE</code> inside ACID transactions), transactional hold-expiry, dual PostgreSQL/SQLite driver, and bcrypt + JWT auth.<br/>
      <b>Result:</b> 8-table schema with 8 query indexes and 15 REST endpoints (<code>&lt;ADD_REAL_METRIC&gt;</code> concurrent booking accuracy).<br/><br/>
      <code>Next.js</code> <code>Node.js</code> <code>PostgreSQL</code> <code>SQLite</code> <code>JWT</code><br/><br/>
      <a href="https://event-booking-system-rosy.vercel.app">Live Demo</a> · <a href="https://github.com/varun-2122/EventFlow">Repo</a>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <b><a href="https://github.com/varun-2122/InterviewHub">InterviewHub</a></b><br/><br/>
      <b>Problem:</b> Live coding interviews fragment across disconnected video, auth, and code-execution tools.<br/>
      <b>Approach:</b> Built real-time workspace with Stream Video SDK, Svix-verified Clerk user sync, Convex subscriptions, Monaco last-writer echo suppression, and Piston remote execution.<br/>
      <b>Result:</b> 4 Convex tables and 15 RBAC-enforced queries/mutations (<code>&lt;ADD_REAL_METRIC&gt;</code> editor sync latency).<br/><br/>
      <code>Next.js 14</code> <code>TypeScript</code> <code>Convex</code> <code>Clerk</code> <code>Stream Video</code> <code>Piston</code><br/><br/>
      <a href="https://interviewhub-project.vercel.app/">Live Demo</a> · <a href="https://github.com/varun-2122/InterviewHub#architecture">Architecture</a>
    </td>
    <td width="50%" valign="top">
      <b><a href="https://github.com/varun-2122/FlyDecode3D">FlyDecode3D</a></b> · <i>In Progress</i><br/><br/>
      <b>Problem:</b> Raw 3D velocity streams accumulate numerical drift and miss adaptive flight-bout boundaries.<br/>
      <b>Approach:</b> Implemented trapezoidal integration with ZUPT drift control, adaptive MAD hysteresis segmentation, saccade detection, and FastAPI WebSocket streaming to React Three Fiber.<br/>
      <b>Result:</b> Synthetic ground-truth fly simulator &amp; live 3D viewer (<code>&lt;ADD_REAL_METRIC&gt;</code> path reconstruction error).<br/><br/>
      <code>Python</code> <code>FastAPI</code> <code>WebSockets</code> <code>Next.js</code> <code>TypeScript</code> <code>Three.js</code><br/><br/>
      <a href="https://github.com/varun-2122/FlyDecode3D#architecture">Architecture</a> · <a href="https://github.com/varun-2122/FlyDecode3D">Repo</a>
    </td>
  </tr>
</table>

<p align="center">
  <a href="https://github.com/varun-2122?tab=repositories"><b>View all repositories →</b></a>
</p>

---

## 🛠️ Tech Stack

<div align="center">

**Languages**
![Python](https://img.shields.io/badge/Python-161B22?style=for-the-badge&logo=python&logoColor=58A6FF)
![Go](https://img.shields.io/badge/Go-161B22?style=for-the-badge&logo=go&logoColor=58A6FF)
![TypeScript](https://img.shields.io/badge/TypeScript-161B22?style=for-the-badge&logo=typescript&logoColor=58A6FF)
![JavaScript](https://img.shields.io/badge/JavaScript-161B22?style=for-the-badge&logo=javascript&logoColor=58A6FF)
![C++](https://img.shields.io/badge/C++-161B22?style=for-the-badge&logo=cplusplus&logoColor=58A6FF)
![SQL](https://img.shields.io/badge/SQL-161B22?style=for-the-badge&logo=sqlite&logoColor=58A6FF)

**Backend**
![Node.js](https://img.shields.io/badge/Node.js-161B22?style=for-the-badge&logo=nodedotjs&logoColor=58A6FF)
![Express](https://img.shields.io/badge/Express-161B22?style=for-the-badge&logo=express&logoColor=58A6FF)
![FastAPI](https://img.shields.io/badge/FastAPI-161B22?style=for-the-badge&logo=fastapi&logoColor=58A6FF)
![Redis](https://img.shields.io/badge/Redis-161B22?style=for-the-badge&logo=redis&logoColor=58A6FF)
![WebSockets](https://img.shields.io/badge/WebSockets-161B22?style=for-the-badge&logo=socketdotio&logoColor=58A6FF)
![Convex](https://img.shields.io/badge/Convex-161B22?style=for-the-badge&logo=convex&logoColor=58A6FF)

**Frontend**
![React](https://img.shields.io/badge/React-161B22?style=for-the-badge&logo=react&logoColor=58A6FF)
![Next.js](https://img.shields.io/badge/Next.js-161B22?style=for-the-badge&logo=nextdotjs&logoColor=58A6FF)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-161B22?style=for-the-badge&logo=tailwindcss&logoColor=58A6FF)

**Data & Infra**
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-161B22?style=for-the-badge&logo=postgresql&logoColor=58A6FF)
![MongoDB](https://img.shields.io/badge/MongoDB-161B22?style=for-the-badge&logo=mongodb&logoColor=58A6FF)
![SQLite](https://img.shields.io/badge/SQLite-161B22?style=for-the-badge&logo=sqlite&logoColor=58A6FF)
![Prisma](https://img.shields.io/badge/Prisma-161B22?style=for-the-badge&logo=prisma&logoColor=58A6FF)
![Docker](https://img.shields.io/badge/Docker-161B22?style=for-the-badge&logo=docker&logoColor=58A6FF)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-161B22?style=for-the-badge&logo=githubactions&logoColor=58A6FF)

</div>

---

## 📊 CP + GitHub Stats

<p align="center">
  <img src="https://github-readme-stats.vercel.app/api?username=varun-2122&show_icons=true&theme=tokyonight&bg_color=0d1117&border_color=30363d&title_color=58a6ff&icon_color=58a6ff&text_color=c9d1d9" height="165" alt="GitHub Stats" />
  <img src="https://github-readme-stats.vercel.app/api/top-langs/?username=varun-2122&layout=compact&theme=tokyonight&bg_color=0d1117&border_color=30363d&title_color=58a6ff&text_color=c9d1d9" height="165" alt="Top Languages" />
  <img src="https://leetcard.jacoblin.cool/<LEETCODE_USERNAME>?theme=dark&font=JetBrains%20Mono&ext=contest" height="165" alt="LeetCode Stats" />
</p>

---

## 🏆 Achievements

- **Competitive Programming:** Codeforces max rating **1609** (top 12% globally) & LeetCode **Knight** peak rating **1857** (top 6% globally); **1,000+** DSA problems solved
- **OPTIGO'26:** **23rd** of **1,200+** participants across **20+ IIITs**
- **Flipkart Grid 8.0:** Top **3.5%** of **500,000+** participants
- **Cognizance 2025 (IIT Roorkee):** **5th Rank**, Snap Syntax Web Dev competition
- **Smart India Hackathon 2024:** Institutional nominee (real-time gunshot detection)

---

## ⚡ Recent Activity

<!--ACTIVITY-START-->
- `2026-12-11` · Pushed [`87e05fc`](https://github.com/varun-2122/FlyDecode3D/commit/87e05fc87550dd21f4de0126b3f887c278262bd1) to `main` in [varun-2122/FlyDecode3D](https://github.com/varun-2122/FlyDecode3D)
- `2026-12-11` · Pushed [`4ced469`](https://github.com/varun-2122/FlyDecode3D/commit/4ced469e790cfb3c390f8f9c127b4a0f7e994a64) to `main` in [varun-2122/FlyDecode3D](https://github.com/varun-2122/FlyDecode3D)
- `2026-12-08` · Pushed [`0288ef7`](https://github.com/varun-2122/FlyDecode3D/commit/0288ef74f2392ffce215317792daf147fd34012d) to `main` in [varun-2122/FlyDecode3D](https://github.com/varun-2122/FlyDecode3D)
- `2026-12-07` · Pushed [`c1d32e7`](https://github.com/varun-2122/FlyDecode3D/commit/c1d32e70e54ec74596a7e1bc554b27a71902ea92) to `main` in [varun-2122/FlyDecode3D](https://github.com/varun-2122/FlyDecode3D)
- `2026-12-06` · Pushed [`94c8281`](https://github.com/varun-2122/FlyDecode3D/commit/94c8281d1d0f7ac664c2521846c783de630c44f6) to `main` in [varun-2122/FlyDecode3D](https://github.com/varun-2122/FlyDecode3D)
<!--ACTIVITY-END-->

---

## 🚀 Contribution Invaders

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/varun-2122/varun-2122/output/rocket-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/varun-2122/varun-2122/output/rocket-light.svg" />
    <img alt="Contribution Rocket Game Animation" src="https://raw.githubusercontent.com/varun-2122/varun-2122/output/rocket-dark.svg" width="100%" />
  </picture>
</p>

---

<div align="center">

🟢 **Open to SDE internships (Jan–Jun 2027 / Summer 2027) | Bhopal, India | Open to relocation**

[![Email](https://img.shields.io/badge/varunn.dixitt@gmail.com-58A6FF?style=for-the-badge&logo=gmail&logoColor=white)](mailto:varunn.dixitt@gmail.com)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](<LINKEDIN_URL>)

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0d1117,50:161b22,100:58a6ff&height=100&section=footer" width="100%" alt="Footer Wave" />

</div>
