-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Servidor: 127.0.0.1
-- Tiempo de generación: 30-11-2026 a las 03:33:11
-- Versión del servidor: 10.4.32-MariaDB
-- Versión de PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `academico1`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `carreras`
--

CREATE TABLE `carreras` (
  `id` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `descripcion` varchar(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Volcado de datos para la tabla `carreras`
--

INSERT INTO `carreras` (`id`, `nombre`, `descripcion`) VALUES
(1, 'Ingenier?a de Software', 'Dise?o, desarrollo y pruebas de sistemas de software.'),
(2, 'Administraci?n de Empresas', 'Gesti?n de organizaciones, finanzas y recursos humanos.'),
(3, 'Dise?o Gr?fico', 'Comunicaci?n visual, branding y creatividad digital.'),
(4, 'Medicina', 'Formaci?n en salud, diagn?stico y atenci?n cl?nica.'),
(5, 'Derecho', 'Estudio de las leyes, justicia y pr?ctica jur?dica.'),
(6, 'Arquitectura', 'Dise?o de espacios, urbanismo y construcci?n.');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `estudiantes`
--

CREATE TABLE `estudiantes` (
  `id` int(11) NOT NULL,
  `nombre` varchar(80) NOT NULL,
  `apellido` varchar(80) NOT NULL,
  `correo` varchar(120) NOT NULL,
  `carrera_id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Volcado de datos para la tabla `estudiantes`
--

INSERT INTO `estudiantes` (`id`, `nombre`, `apellido`, `correo`, `carrera_id`) VALUES
(181, 'Paula', 'Reyes', 'paula.reyes@correo.com', 4),
(182, 'Nicolás', 'Aguilar', 'nicolas.aguilar@correo.com', 4),
(183, 'Martina', 'Delgado', 'martina.delgado@correo.com', 4),
(184, 'Emilio', 'Paredes', 'emilio.paredes@correo.com', 4),
(185, 'Renata', 'Campos', 'renata.campos@correo.com', 5),
(186, 'Tomás', 'Guerrero', 'tomas.guerrero@correo.com', 5),
(187, 'Julia', 'Salazar', 'julia.salazar@correo.com', 5),
(188, 'Felipe', 'Ibarra', 'felipe.ibarra@correo.com', 5),
(189, 'Alejandra', 'Fuentes', 'alejandra.fuentes@correo.com', 6),
(190, 'Rodrigo', 'Medina', 'rodrigo.medina@correo.com', 6),
(191, 'Fernanda', 'Cortés', 'fernanda.cortes@correo.com', 6),
(192, 'Ricardo', 'Peña', 'ricardo.pena@correo.com', 6),
(193, 'Prueba', 'Thunder', 'prueba.thunder@correo.com', 4),
(195, 'Moises', 'Mariño', 'mrmarino@umsa.bo', 5);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `tokens_revocados`
--

CREATE TABLE `tokens_revocados` (
  `jti` varchar(64) NOT NULL,
  `expira_en` datetime NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Volcado de datos para la tabla `tokens_revocados`
--

INSERT INTO `tokens_revocados` (`jti`, `expira_en`) VALUES
('0eb1f563-ee0f-4653-9e7c-d35bebbd4aae', '2026-11-29 22:52:33'),
('98b80567-80dd-4071-993f-7437c7b97503', '2026-11-29 22:53:46'),
('e51547fd-082b-408d-b986-1fc69ecd0207', '2026-11-29 22:54:06');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `usuarios`
--

CREATE TABLE `usuarios` (
  `id` int(11) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `rol` enum('admin','editor') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Volcado de datos para la tabla `usuarios`
--

INSERT INTO `usuarios` (`id`, `username`, `password_hash`, `rol`) VALUES
(1, 'admin', 'scrypt:32768:8:1$pqHtkwHEpdHfHp8I$a1ef12bbeb738a60bfac406c7e957f3d616adf3c746cb5b560fb27cf1731d2749265c5530a81a4f0a31f5fc5e437fb7c5f2add7aaae1c45cca1d1f567298b4f5', 'admin'),
(2, 'editor', 'scrypt:32768:8:1$CpmiHcMALjQZdV5R$d8eb70f899231e0d64360ed07830bf68e9b40df91785b64f7a06f181722953013e14a357c0d9c4c1a3d2aab7dbf70a5de41f04ceaf13c5a9aaac7f23d31954c3', 'editor'),
(3, 'moises', 'scrypt:32768:8:1$0rlRmdkpuOQlVNXz$cf6ebbc9bfa78c85ffb1b1ebdedc46ffb22d755cb327ed81fdd2da91aa9d1fcb4fdc2033396eb13ced2135bc3572a3dfbd7573156aae163424d5a423e895b62b', 'admin');

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `carreras`
--
ALTER TABLE `carreras`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `nombre` (`nombre`);

--
-- Indices de la tabla `estudiantes`
--
ALTER TABLE `estudiantes`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `correo` (`correo`),
  ADD KEY `fk_estudiantes_carrera` (`carrera_id`);

--
-- Indices de la tabla `tokens_revocados`
--
ALTER TABLE `tokens_revocados`
  ADD PRIMARY KEY (`jti`);

--
-- Indices de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `carreras`
--
ALTER TABLE `carreras`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- AUTO_INCREMENT de la tabla `estudiantes`
--
ALTER TABLE `estudiantes`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=196;

--
-- AUTO_INCREMENT de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `estudiantes`
--
ALTER TABLE `estudiantes`
  ADD CONSTRAINT `fk_estudiantes_carrera` FOREIGN KEY (`carrera_id`) REFERENCES `carreras` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
