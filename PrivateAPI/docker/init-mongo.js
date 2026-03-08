/**
 * Script d'initialisation MongoDB pour kifekwa
 * 
 * Crée la base de données et un utilisateur applicatif
 */

// Connexion à la base de données
db = db.getSiblingDB('kifekwa');

// Création d'un utilisateur applicatif
db.createUser({
    user: 'fastforge_user',
    pwd: 'fastforge_password_change_me',
    roles: [
        {
            role: 'readWrite',
            db: 'kifekwa'
        }
    ]
});

// Création des collections initiales
db.createCollection('users');
db.createCollection('sessions');

// Index de base
db.users.createIndex({ "email": 1 }, { unique: true });
db.users.createIndex({ "public_id": 1 }, { unique: true });

print('✅ MongoDB initialized successfully for kifekwa');