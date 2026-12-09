This is the AERO-GUARD Next.js dashboard. See the [project setup](../README.md) for backend and frontend installation.

The aerial flight panel has separate **Manual control** and **Start autonomous follow** options. Connect controls, take off manually, choose a visible aerial person or reviewed ReID candidate, and explicitly start follow. Manual pads, hover, and landing cancel following. Target loss or stale video stops it until an operator selects again.

Keep the aerial feed open. Real flight requires the live Tello camera; uploaded footage and synthetic targets are for simulated control only. Follow assumes a forward-facing camera and uses limited yaw and forward/back commands. It has no obstacle avoidance or measured distance control, and real flight remains unverified. See the [control guide](../docs/tello-manual-control.md).

## Getting Started

First, run the development server:

```bash
npm run dev
# or
yarn dev
# or
pnpm dev 
# or
bun dev
```

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

You can start editing the page by modifying `app/page.tsx`. The page auto-updates as you edit the file.

This project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to automatically optimize and load [Geist](https://vercel.com/font), a new font family for Vercel.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
