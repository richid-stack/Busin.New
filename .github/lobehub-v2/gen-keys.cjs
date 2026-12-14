// Makes the signing keys LobeHub v2 needs (same method as its own setup.sh).
const c = require('crypto')
const { privateKey, publicKey } = c.generateKeyPairSync('rsa', { modulusLength: 2048 })
const meta = { alg: 'RS256', kid: c.randomBytes(8).toString('hex'), use: 'sig' }
console.log('JWKS_KEY=' + JSON.stringify({ keys: [{ ...privateKey.export({ format: 'jwk' }), ...meta }] }))
console.log('JWKS_PUBLIC_KEY=' + JSON.stringify({ keys: [{ ...publicKey.export({ format: 'jwk' }), ...meta }] }))
