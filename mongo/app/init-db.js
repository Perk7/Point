// rs.initiate(
//   {
//     _id: "rs0",
//     version: 1,
//     members: [
//       { _id: 0, host: "mongo:27017", priority: 1 }
//     ]
//   }
// )

// db = db.getSiblingDB("Chatsnmessages")

// db.createCollection("chats", {
//     changeStreamPreAndPostImages: { enabled: true },
//     validator: {
//       $jsonSchema: {
//         bsonType: "object",
//         required: ["members"],
//         properties: {
//           name: {
//             bsonType: ["string", "null"],
//           },
//           avatar: {
//             bsonType: ["string", "null"],
//           },
//           admin: {
//             bsonType: ["string", "null"],
//           },
//           members: {
//             bsonType: "array",
//             items: {
//               bsonType: "string",
//               description: "emails"
//             }
//           },
//           lastUpdated: {
//             bsonType: ['objectId', "null"],
//           },
//           unreadCounts: {
//             bsonType: "object",
//             additionalProperties: {
//               bsonType: "int"
//             }
//           },
//           createdAt: {
//               bsonType: "long",
//           }
//         }
//       }
//     }
//   });

// db.createCollection("messages",{
//     changeStreamPreAndPostImages: { enabled: true },
//     validator:{
//         $jsonSchema:{
//             bsonType: "object",
//             required: ["chatid","time","sender","read","changed"],
//             properties: {
//                 chatid: {
//                     bsonType: "string",
//                 },
//                 time: {
//                     bsonType: "long",
//                 },
//                 sender: {
//                     bsonType: "string",
//                 },
//                 text: {
//                     bsonType: ["string","null"],
//                 },
//                 media: {
//                     bsonType: "array",
//                     items:{
//                         bsonType: "string",
//                     }
//                 },
//                 read:{
//                     bsonType: "array",
//                     items: {
//                         bsonType: "string",
//                         description: "emails"
//                     }
//                 },
//                 reply:{
//                     bsonType: ["int","null"],
//                 },
//                 changed:{
//                     bsonType: "bool",
//                 },
//                 resend:{
//                     bsonType: ["int","null"],
//                 }
//             }
//         }
//     }

// });


// db.messages.find().forEach(function(message) {
//   var chatId;
//   try {
//     chatId = new ObjectId(message.chatid); // Преобразование строки в ObjectId
//   } catch (e) {
//     print(`Неверный chatid для сообщения ${message._id}: ${message.chatid}`);
//     return;
//   }
//   var chat = db.chats.findOne({ _id: chatId }, { members: 1 }); // Найти чат
//   if (chat) {
//     // Добавить участников чата в `read`, избегая дубликатов
//     db.messages.updateOne(
//       { _id: message._id },
//       { $addToSet: { read: { $each: chat.members } } }
//     );
//   } else {
//     print(`Чат не найден для сообщения ${message._id}: ${message.chatid}`);
//   }
// });

// db.chats.updateOne(
//   { _id: ObjectId('6837176699eadf2823860bfb') },
//   [{
//     $set: {
//       unreadCounts: {
//           $arrayToObject: { // Преобразовать массив members в объект
//               $map: {
//                   input: "$members",
//                   as: "member",
//                   in: { k: "$$member", v: 0 } // Каждый участник -> ключ: участник, значение: 0
//               }
//           }
//       }
//     }
//   }]
// );

// db.runCommand({
//   collMod: "messages",
//   changeStreamPreAndPostImages: { enabled: true }
// })

// db.runCommand({
//   collMod: "chats",
//   changeStreamPreAndPostImages: { enabled: true }
// })