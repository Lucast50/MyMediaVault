-- Obras: el id lo asigna SERIAL en orden de inserción (1, 2, 3...)
INSERT INTO media (title, type, year, creator, score, image)
VALUES ('Red Dead Redemption 2', 'videojuego', 2018, 'Rockstar Games', 9.7,'assets/Imagenes/red-dead_redemption-2.jpg'),
        ('Red Dead Redemption', 'videojuego', 2009, 'Rockstar Games', 9.8, 'assets/Imagenes/Red_Dead_Redemption.jpg'),
        ('Doom Eternal', 'videojuego', 2020, 'Panic Button y id Software', 8.5, 'assets/Imagenes/DOOM_Eternal.jpg'),
        ('El Martin Fierro', 'libro', 1872, 'Jose Hernandez', 9.8,'assets/Imagenes/El_Martin_Fierro.jpg'),
        ('La Invencion de Morel', 'libro', 1940, 'Adolfo Bioy Casares', 9.8,'assets/Imagenes/La_invencion_de_Morel.jpg'),
        ('Ruinas Circulares', 'libro', 1940, 'Jorge Luis Borges', 9.8,'assets/Imagenes/Las_ruinas_circulares.jpg'),
        ('Rocky IV', 'pelicula', 1985, 'Silvester Stallone', 6.9,'assets/Imagenes/Rocky_IV.jpg'),
        ('Iron Man 2', 'pelicula', 2010, 'Jon Favreau', 6.9,'assets/Imagenes/Iron_Man_2.jpg'),
        ('El Irlandes', 'pelicula', 2019, 'Martin Scorsese', 7.8,'assets/Imagenes/El_irlandes.jpg');

--     con el libro y la película incluidos) ...

-- Reseñas: media_id = el id que SERIAL le dio a cada obra arriba
INSERT INTO reviews (media_id, author, score, body, recommends)
VALUES
    -- 1 · Red Dead Redemption 2
    (1, 'Julio Cesar',     9.5, 'La historia de Arthur Morgan es lo mejor que jugue en mi vida. El mundo abierto se siente vivo.', TRUE),
    (1, 'Juan Chotalarga', 3.2, 'Muy mal optimizado en PC, se rompe cada dos segundos. La historia salva un juego que no anda.', FALSE),
    -- 2 · Red Dead Redemption
    (2, 'VaqueraDigital',  9.0, 'El origen de todo: mas chico que el 2 pero con un final que no se olvida.', TRUE),
    (2, 'CriticonMax',     5.5, 'Se siente viejo: controles rigidos y misiones repetitivas. Jugable, pero no mas.', FALSE),
    -- 3 · Doom Eternal
    (3, 'SlayerFan',       9.2, 'Pura adrenalina: el combate es un baile de sangre y gloria. Rip and tear hasta el final.', TRUE),
    (3, 'PadreCansado',    4.0, 'Demasiado intenso para mi: a los veinte minutos ya no sabia donde estaba ni que apretar.', FALSE),
    -- 4 · El Martin Fierro
    (4, 'ProfeDeLetras',  10.0, 'El poema nacional: la ida y la vuelta del gaucho en versos que suenan a guitarra.', TRUE),
    (4, 'LectorImpaciente',5.0, 'Importantisimo para la cultura, pero el verso se me hizo eterno y no pude terminarlo.', FALSE),
    -- 5 · La Invencion de Morel
    (5, 'BioyFanatica',    9.8, 'Una maquina de precision: cada relectura revela una capa nueva. Ciencia ficcion perfecta.', TRUE),
    (5, 'TuristaLiterario',6.0, 'La idea es brillante pero el narrador me resulto insoportable hasta la mitad.', FALSE),
    -- 6 · Ruinas Circulares
    (6, 'BorgianoTotal',   9.5, 'Un cuento que es un espejo infinito: lo termine y volvi a empezarlo para entenderlo.', TRUE),
    (6, 'FervorDeLector',  4.5, 'Me perdi en la primera pagina y no volvi a encontrarme. Borges no era para esa tarde.', FALSE),
    -- 7 · Rocky IV
    (7, 'OjosDeTigre',     8.0, 'Pelicula de golpes y corazon: entrenamiento en la nieve y pelea final inolvidables.', TRUE),
    (7, 'CinefiloSerio',   3.5, 'Guion de poster: todo es montaje musical y ninguna escena se sostiene sola.', FALSE),
    -- 8 · Iron Man 2
    (8, 'MarvelZurdo',     7.5, 'Whiplash y la valija de Tony: caos entretenido con escenas que ya son clasicas.', TRUE),
    (8, 'VillanoSinMas',   4.0, 'Tres villanos que no funcionan y un Tony insoportable toda la pelicula. Floja.', FALSE),
    -- 9 · El Irlandes
    (9, 'ScorseseClub',    9.0, 'Tres horas y media que se pasan volando: una epopeya sobre la lealtad y el tiempo.', TRUE),
    (9, 'RelojDeCine',     2.5, 'Interminable: la desedicion digital distrae mas que la historia que cuenta.', FALSE);
