-- Mecánicos que solo trabajan como ayudantes: entran al equipo de un líder pero nunca dirigen
-- un proyecto. Al entrar a un equipo reciben un mensaje que les dice con qué líder les tocó.

ALTER TABLE mecanicos ADD COLUMN solo_ayudante INTEGER NOT NULL DEFAULT 0 CHECK (solo_ayudante IN (0, 1));

PRAGMA user_version = 18;
