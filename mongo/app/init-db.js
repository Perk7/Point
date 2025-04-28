db = db.getSiblingDB("Chatsnmessages")

db.createCollection("chats", {
    changeStreamPreAndPostImages: { enabled: true },
    validator: {
      $jsonSchema: {
        bsonType: "object",
        required: ["members"],
        properties: {
          name: {
            bsonType: ["string", "null"],
          },
          avatar: {
            bsonType: ["string", "null"],
          },
          members: {
            bsonType: "array",
            items: {
              bsonType: "string",
              description: "emails"
            }
          },
          lastUpdated: {
            bsonType: ["int", "null"],
          }
        }
      }
    }
  });

db.createCollection("messages",{
    changeStreamPreAndPostImages: { enabled: true },
    validator:{
        $jsonSchema:{
            bsonType: "object",
            required: ["chatid","time","sender","read","changed"],
            properties: {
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
                read:{
                    bsonType: "array",
                    items: {
                        bsonType: "string",
                        description: "emails"
                    }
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
