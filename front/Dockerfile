FROM node

WORKDIR /front

COPY app/package*.json ./
RUN npm install

COPY app ./

RUN npm run build

EXPOSE 5173

#CMD ["npm", "run", "dev"]
CMD ["npx", "serve", "-s", "dist", "-l", "5173"]