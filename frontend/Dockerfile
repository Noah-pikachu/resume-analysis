FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

ENV NODE_ENV=production
RUN npm run generate

EXPOSE 3000
# Static SPA: preview prerendered output
# -s: SPA fallback to index.html for client-side routes
CMD ["./node_modules/.bin/serve", ".output/public", "-l", "3000", "-s"]
