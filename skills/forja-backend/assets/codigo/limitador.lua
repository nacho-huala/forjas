-- Cubo de fichas atómico para Valkey o Redis. Usa el reloj del servidor, no el de cada proceso.
-- KEYS[1] = clave · ARGV = capacidad, fichas por segundo, costo
-- Devuelve {permitido 0/1, fichas restantes, milisegundos hasta poder reintentar}
local capacidad, ritmo, costo = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local t = redis.call('TIME')
local ahora = t[1] * 1000 + math.floor(t[2] / 1000)
local previo = redis.call('HMGET', KEYS[1], 'fichas', 'ms')
local fichas = tonumber(previo[1]) or capacidad
local antes = tonumber(previo[2]) or ahora
fichas = math.min(capacidad, fichas + math.max(0, ahora - antes) / 1000 * ritmo)
local permitido, espera = 0, 0
if fichas >= costo then
  fichas = fichas - costo
  permitido = 1
else
  espera = math.ceil((costo - fichas) / ritmo * 1000)
end
redis.call('HSET', KEYS[1], 'fichas', fichas, 'ms', ahora)
redis.call('PEXPIRE', KEYS[1], math.ceil(capacidad / ritmo * 1000) + 1000)
return {permitido, math.floor(fichas), espera}
