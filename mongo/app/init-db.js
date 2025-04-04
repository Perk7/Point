db = db.getSiblingDB("Chatsnmessages")
/*
Chat 
- id: int
- members [...email(str)] 

Message
- id: int
- chatid: int
- time: timestamp(int)
- sender: email(str)
- text: str | null
- media: [...link(str)] | null
- status: sending/sent/read/error
- reply: id | null
- changed: boolean
- resend: id | null
*/
db.createCollection("chats", {
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["id", "members"],
        properties: {
          id: {
            bsonType: "int",
          },
          members: {
            bsonType: "array",
            items: {
              bsonType: "string",
              description: "emails"
            }
          }
        }
      }
    }
  });

db.createCollection("messages",{
    validator:{
        $jsonSchema:{
            bsonType: "object",
            required: ["id","chatid","time","sender","text","media","status","reply","changed","resend"],
            properties: {
                id: {
                    bsonType: "int",
                },
                chatid: {
                    bsonType: "int",
                },
                time: {
                    bsonType: "int",
                },
                sender: {
                    bsonType: "string",
                },
                text: {
                    bsonType: ["string","null"],
                },
                media: {
                    bsonType: "array",
                    items:{
                        bsonType: "string",
                    }
                },
                status:{
                    bsonType: "string",
                    enum: ["sending", "sent", "read", "error"],
                },
                reply:{
                    bsonType: ["int","null"],
                },
                changed:{
                    bsonType: "bool",
                },
                resend:{
                    bsonType: ["int","null"],
                }
            }
        }
    }

});