
/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `movilidad_db` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci */;

USE `movilidad_db`;
DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `auth_group` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group` ENABLE KEYS */;
DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `auth_group_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `auth_group_permissions` ENABLE KEYS */;
DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=49 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `auth_permission` DISABLE KEYS */;
INSERT INTO `auth_permission` VALUES
(1,'Can add log entry',1,'add_logentry'),
(2,'Can change log entry',1,'change_logentry'),
(3,'Can delete log entry',1,'delete_logentry'),
(4,'Can view log entry',1,'view_logentry'),
(5,'Can add permission',2,'add_permission'),
(6,'Can change permission',2,'change_permission'),
(7,'Can delete permission',2,'delete_permission'),
(8,'Can view permission',2,'view_permission'),
(9,'Can add group',3,'add_group'),
(10,'Can change group',3,'change_group'),
(11,'Can delete group',3,'delete_group'),
(12,'Can view group',3,'view_group'),
(13,'Can add content type',4,'add_contenttype'),
(14,'Can change content type',4,'change_contenttype'),
(15,'Can delete content type',4,'delete_contenttype'),
(16,'Can view content type',4,'view_contenttype'),
(17,'Can add session',5,'add_session'),
(18,'Can change session',5,'change_session'),
(19,'Can delete session',5,'delete_session'),
(20,'Can view session',5,'view_session'),
(21,'Can add usuario',6,'add_usuario'),
(22,'Can change usuario',6,'change_usuario'),
(23,'Can delete usuario',6,'delete_usuario'),
(24,'Can view usuario',6,'view_usuario'),
(25,'Can add empleado',7,'add_empleado'),
(26,'Can change empleado',7,'change_empleado'),
(27,'Can delete empleado',7,'delete_empleado'),
(28,'Can view empleado',7,'view_empleado'),
(29,'Can add contratacion',8,'add_contratacion'),
(30,'Can change contratacion',8,'change_contratacion'),
(31,'Can delete contratacion',8,'delete_contratacion'),
(32,'Can view contratacion',8,'view_contratacion'),
(33,'Can add pago',9,'add_pago'),
(34,'Can change pago',9,'change_pago'),
(35,'Can delete pago',9,'delete_pago'),
(36,'Can view pago',9,'view_pago'),
(37,'Can add nomina',10,'add_nomina'),
(38,'Can change nomina',10,'change_nomina'),
(39,'Can delete nomina',10,'delete_nomina'),
(40,'Can view nomina',10,'view_nomina'),
(41,'Can add evaluacion',11,'add_evaluacion'),
(42,'Can change evaluacion',11,'change_evaluacion'),
(43,'Can delete evaluacion',11,'delete_evaluacion'),
(44,'Can view evaluacion',11,'view_evaluacion'),
(45,'Can add clima laboral',12,'add_climalaboral'),
(46,'Can change clima laboral',12,'change_climalaboral'),
(47,'Can delete clima laboral',12,'delete_climalaboral'),
(48,'Can view clima laboral',12,'view_climalaboral');
/*!40000 ALTER TABLE `auth_permission` ENABLE KEYS */;
DROP TABLE IF EXISTS `core_usuario`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_usuario` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  `rol` varchar(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `core_usuario` DISABLE KEYS */;
INSERT INTO `core_usuario` VALUES
(1,'pbkdf2_sha256$870000$SF87J8VBq9W8YyDoLdtd5R$EYa1VfEcGqPiLwiKJWKS3uHPc8iCWbAai8EXeONeCW4=',NULL,1,'admin','','','',1,1,'2026-12-02 04:18:50.753001',''),
(2,'pbkdf2_sha256$870000$j5fscYWhmWevH2XUU7ldoi$zpKSJssXyWMGGahQo2d+6BcrHCpwWpyK1zsHfzEqysg=',NULL,0,'trafico','Tráfico y control','','',0,1,'2026-12-02 04:18:51.026071','trafico'),
(3,'pbkdf2_sha256$870000$Ad6YINE5PqOQmg7I3pKgsf$ZA6RoUGcRoSOCIGyjugKsVZdOJBK9cZKS61KNxkIcOU=',NULL,0,'operativo','Personal operativo de ruta','','',0,1,'2026-12-02 04:18:51.284963','operativo'),
(4,'pbkdf2_sha256$870000$biNivbe0nNYiMGXbeKgbW5$hFGRxBDxDVl3eotqOEwMtQO3R6ahozcz6Bl5Jlod/fo=',NULL,0,'atencion','Atención al usuario','','',0,1,'2026-12-02 04:18:51.539408','atencion'),
(5,'pbkdf2_sha256$870000$jdTdv7SP4WL6XCOcxp51L7$C+ceUyhHnccSFnNHPIS54TqDReMhVfpkCn+brRY0cyQ=',NULL,0,'flota','Mantenimiento de flota','','',0,1,'2026-12-02 04:18:51.790119','flota'),
(6,'pbkdf2_sha256$870000$VUSpCVAEtOUVoVSb6MxVqV$j7C3LCDuX6Q4XCsKLEOzAqgNoCayrop69rSZGhENRH4=',NULL,0,'infra','Mantenimiento de infraestructura','','',0,1,'2026-12-02 04:18:52.044078','infra'),
(7,'pbkdf2_sha256$870000$VA8oWNpJFdzIGJzozcZFTI$Fu8ZaY3781iyvNSXaERHgj2nNz8u+TwooTWrTJk2Vwo=',NULL,0,'ingenieria','Ingeniería y proyectos','','',0,1,'2026-12-02 04:18:52.304079','ingenieria'),
(8,'pbkdf2_sha256$870000$6lX17DMDB3vRowCvtiYvx2$jXQ4F5gGH3W9EMZc+H6fizDR88SYFnefIzCZFXNdnK4=',NULL,0,'rh','Recursos humanos','','',0,1,'2026-12-02 04:18:52.555744','rh'),
(9,'pbkdf2_sha256$870000$SfRKwufw5GR3Rg6wXG0nhT$ZMDA6CCWU6f98PTRj+oo0s1SVE1Evp03NT4vrE8CPiE=',NULL,0,'seguridad','Seguridad y jurídico','','',0,1,'2026-12-02 04:18:52.809410','seguridad');
/*!40000 ALTER TABLE `core_usuario` ENABLE KEYS */;
DROP TABLE IF EXISTS `core_usuario_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_usuario_groups` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `usuario_id` bigint(20) NOT NULL,
  `group_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_usuario_group` (`usuario_id`,`group_id`),
  KEY `group_id` (`group_id`),
  CONSTRAINT `core_usuario_groups_ibfk_1` FOREIGN KEY (`usuario_id`) REFERENCES `core_usuario` (`id`) ON DELETE CASCADE,
  CONSTRAINT `core_usuario_groups_ibfk_2` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `core_usuario_groups` DISABLE KEYS */;
/*!40000 ALTER TABLE `core_usuario_groups` ENABLE KEYS */;
DROP TABLE IF EXISTS `core_usuario_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `core_usuario_user_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `usuario_id` bigint(20) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_usuario_perm` (`usuario_id`,`permission_id`),
  KEY `permission_id` (`permission_id`),
  CONSTRAINT `core_usuario_user_permissions_ibfk_1` FOREIGN KEY (`usuario_id`) REFERENCES `core_usuario` (`id`) ON DELETE CASCADE,
  CONSTRAINT `core_usuario_user_permissions_ibfk_2` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `core_usuario_user_permissions` DISABLE KEYS */;
/*!40000 ALTER TABLE `core_usuario_user_permissions` ENABLE KEYS */;
DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_core_usuario_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_core_usuario_id` FOREIGN KEY (`user_id`) REFERENCES `core_usuario` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `django_admin_log` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_admin_log` ENABLE KEYS */;
DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `django_content_type` DISABLE KEYS */;
INSERT INTO `django_content_type` VALUES
(1,'admin','logentry'),
(3,'auth','group'),
(2,'auth','permission'),
(4,'contenttypes','contenttype'),
(6,'core','usuario'),
(12,'recursos_humanos','climalaboral'),
(8,'recursos_humanos','contratacion'),
(7,'recursos_humanos','empleado'),
(11,'recursos_humanos','evaluacion'),
(10,'recursos_humanos','nomina'),
(9,'recursos_humanos','pago'),
(5,'sessions','session');
/*!40000 ALTER TABLE `django_content_type` ENABLE KEYS */;
DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `django_migrations` DISABLE KEYS */;
INSERT INTO `django_migrations` VALUES
(1,'core','0001_initial','2026-12-02 04:18:50.187249'),
(2,'contenttypes','0001_initial','2026-12-02 04:18:50.195898'),
(3,'admin','0001_initial','2026-12-02 04:18:50.209818'),
(4,'admin','0002_logentry_remove_auto_add','2026-12-02 04:18:50.213407'),
(5,'admin','0003_logentry_add_action_flag_choices','2026-12-02 04:18:50.216173'),
(6,'contenttypes','0002_remove_content_type_name','2026-12-02 04:18:50.232975'),
(7,'auth','0001_initial','2026-12-02 04:18:50.267596'),
(8,'auth','0002_alter_permission_name_max_length','2026-12-02 04:18:50.275616'),
(9,'auth','0003_alter_user_email_max_length','2026-12-02 04:18:50.280427'),
(10,'auth','0004_alter_user_username_opts','2026-12-02 04:18:50.283995'),
(11,'auth','0005_alter_user_last_login_null','2026-12-02 04:18:50.287645'),
(12,'auth','0006_require_contenttypes_0002','2026-12-02 04:18:50.288417'),
(13,'auth','0007_alter_validators_add_error_messages','2026-12-02 04:18:50.291582'),
(14,'auth','0008_alter_user_username_max_length','2026-12-02 04:18:50.295237'),
(15,'auth','0009_alter_user_last_name_max_length','2026-12-02 04:18:50.298834'),
(16,'auth','0010_alter_group_name_max_length','2026-12-02 04:18:50.305356'),
(17,'auth','0011_update_proxy_permissions','2026-12-02 04:18:50.313089'),
(18,'auth','0012_alter_user_first_name_max_length','2026-12-02 04:18:50.316557'),
(19,'sessions','0001_initial','2026-12-02 04:18:50.322926');
/*!40000 ALTER TABLE `django_migrations` ENABLE KEYS */;
DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `django_session` DISABLE KEYS */;
/*!40000 ALTER TABLE `django_session` ENABLE KEYS */;
DROP TABLE IF EXISTS `rh_clima`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rh_clima` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `fecha` date NOT NULL,
  `area` varchar(60) NOT NULL,
  `satisfaccion` tinyint(3) unsigned NOT NULL,
  `comunicacion` tinyint(3) unsigned NOT NULL,
  `ambiente` tinyint(3) unsigned NOT NULL,
  `comentario` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `rh_clima` DISABLE KEYS */;
INSERT INTO `rh_clima` VALUES
(1,'2026-10-05','Tráfico y control',4,4,4,'Buen equipo, turnos largos.'),
(2,'2026-10-05','Personal operativo',3,3,4,'Pedimos más descansos entre turnos.'),
(3,'2026-10-06','Atención al usuario',4,5,4,NULL),
(4,'2026-10-06','Mantenimiento de flota',3,3,3,'Falta herramienta en el taller.'),
(5,'2026-10-07','Mantenimiento de infraestructura',4,4,5,NULL),
(6,'2026-10-07','Ingeniería y proyectos',5,4,5,'Buena comunicación con dirección.'),
(7,'2026-10-08','Recursos humanos',4,4,4,NULL),
(8,'2026-10-08','Seguridad y jurídico',3,4,3,'Cargas de trabajo desiguales.'),
(9,'2026-10-09','Personal operativo',4,3,4,NULL),
(10,'2026-10-09','Tráfico y control',5,4,4,'Muy buen ambiente.'),
(11,'2026-10-10','Atención al usuario',3,4,4,'Más capacitación en quejas.'),
(12,'2026-10-10','Mantenimiento de flota',4,3,4,NULL);
/*!40000 ALTER TABLE `rh_clima` ENABLE KEYS */;
DROP TABLE IF EXISTS `rh_contratacion`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rh_contratacion` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `empleado_id` bigint(20) NOT NULL,
  `tipo_contrato` varchar(20) NOT NULL,
  `fecha_inicio` date NOT NULL,
  `fecha_fin` date DEFAULT NULL,
  `puesto` varchar(100) NOT NULL,
  `salario_mensual` decimal(10,2) NOT NULL,
  `estatus` varchar(12) NOT NULL,
  `observaciones` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `empleado_id` (`empleado_id`),
  CONSTRAINT `rh_contratacion_ibfk_1` FOREIGN KEY (`empleado_id`) REFERENCES `rh_empleado` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `rh_contratacion` DISABLE KEYS */;
INSERT INTO `rh_contratacion` VALUES
(1,1,'Indeterminado','2019-03-04',NULL,'Jefa de Recursos Humanos',38000.00,'vigente',NULL),
(2,2,'Indeterminado','2021-06-14',NULL,'Analista de nómina',22000.00,'vigente',NULL),
(3,3,'Indeterminado','2020-01-20',NULL,'Operadora de tren',18500.00,'vigente',NULL),
(4,4,'Indeterminado','2018-09-10',NULL,'Técnico de mantenimiento',24000.00,'vigente',NULL),
(5,5,'Determinado','2022-02-01','2027-01-31','Ingeniera de proyectos',32000.00,'vigente','Por vencer: revisar renovación'),
(6,6,'Indeterminado','2017-11-06',NULL,'Controlador de tráfico',26500.00,'vigente',NULL),
(7,7,'Determinado','2023-05-15','2027-05-14','Agente de atención al usuario',15500.00,'vigente','Contrato de 4 años'),
(8,8,'Indeterminado','2021-08-23',NULL,'Oficial de seguridad',19800.00,'vigente','Con prestaciones de ley'),
(9,9,'Indeterminado','2016-04-18',NULL,'Supervisora de vías',29000.00,'vigente',NULL),
(10,10,'Indeterminado','2019-10-07',NULL,'Abogado',34000.00,'vigente',NULL);
/*!40000 ALTER TABLE `rh_contratacion` ENABLE KEYS */;
DROP TABLE IF EXISTS `rh_empleado`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rh_empleado` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `numero_empleado` varchar(10) NOT NULL,
  `nombre` varchar(80) NOT NULL,
  `apellidos` varchar(120) NOT NULL,
  `puesto` varchar(100) NOT NULL,
  `area` varchar(60) NOT NULL,
  `fecha_ingreso` date NOT NULL,
  `salario_mensual` decimal(10,2) NOT NULL,
  `estatus` varchar(12) NOT NULL DEFAULT 'activo',
  PRIMARY KEY (`id`),
  UNIQUE KEY `numero_empleado` (`numero_empleado`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `rh_empleado` DISABLE KEYS */;
INSERT INTO `rh_empleado` VALUES
(1,'E-001','Laura','Méndez Ríos','Jefa de Recursos Humanos','Recursos humanos','2019-03-04',38000.00,'activo'),
(2,'E-002','Carlos','Hernández Soto','Analista de nómina','Recursos humanos','2021-06-14',22000.00,'activo'),
(3,'E-003','Ana','Gutiérrez Pérez','Operadora de tren','Personal operativo','2020-01-20',18500.00,'activo'),
(4,'E-004','Miguel','Torres Lara','Técnico de mantenimiento','Mantenimiento de flota','2018-09-10',24000.00,'activo'),
(5,'E-005','Sofía','Ramírez Cruz','Ingeniera de proyectos','Ingeniería y proyectos','2022-02-01',32000.00,'activo'),
(6,'E-006','Jorge','Castillo Vega','Controlador de tráfico','Tráfico y control','2017-11-06',26500.00,'activo'),
(7,'E-007','Daniela','Ortiz Luna','Agente de atención al usuario','Atención al usuario','2023-05-15',15500.00,'activo'),
(8,'E-008','Roberto','Salinas Mora','Oficial de seguridad','Seguridad y jurídico','2021-08-23',19800.00,'activo'),
(9,'E-009','Patricia','Navarro Díaz','Supervisora de vías','Mantenimiento de infraestructura','2016-04-18',29000.00,'activo'),
(10,'E-010','Luis','Fernández Ibarra','Abogado','Seguridad y jurídico','2019-10-07',34000.00,'activo');
/*!40000 ALTER TABLE `rh_empleado` ENABLE KEYS */;
DROP TABLE IF EXISTS `rh_evaluacion`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rh_evaluacion` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `empleado_id` bigint(20) NOT NULL,
  `periodo` varchar(10) NOT NULL,
  `puntualidad` tinyint(3) unsigned NOT NULL,
  `calidad_trabajo` tinyint(3) unsigned NOT NULL,
  `trabajo_equipo` tinyint(3) unsigned NOT NULL,
  `calificacion_final` decimal(4,2) NOT NULL,
  `evaluador` varchar(100) NOT NULL,
  `comentarios` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `empleado_id` (`empleado_id`),
  CONSTRAINT `rh_evaluacion_ibfk_1` FOREIGN KEY (`empleado_id`) REFERENCES `rh_empleado` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `rh_evaluacion` DISABLE KEYS */;
INSERT INTO `rh_evaluacion` VALUES
(1,1,'2026-S1',9,9,10,9.33,'Laura Méndez Ríos','Excelente liderazgo del área.'),
(2,2,'2026-S1',8,9,8,8.33,'Laura Méndez Ríos','Entrega nóminas a tiempo.'),
(3,3,'2026-S1',10,8,9,9.00,'Laura Méndez Ríos','Cero retardos en el semestre.'),
(4,4,'2026-S1',7,9,8,8.00,'Laura Méndez Ríos','Buena calidad técnica; mejorar reportes.'),
(5,5,'2026-S1',8,10,9,9.00,'Laura Méndez Ríos','Proyecto de nueva línea en tiempo.'),
(6,6,'2026-S1',9,8,8,8.33,'Laura Méndez Ríos',NULL),
(7,7,'2026-S1',7,8,9,8.00,'Laura Méndez Ríos','Excelente trato a usuarios.'),
(8,8,'2026-S1',8,7,8,7.67,'Laura Méndez Ríos','Requiere capacitación en protocolos.'),
(9,9,'2026-S1',9,9,8,8.67,'Laura Méndez Ríos',NULL),
(10,10,'2026-S1',8,9,9,8.67,'Laura Méndez Ríos','Casos legales resueltos.');
/*!40000 ALTER TABLE `rh_evaluacion` ENABLE KEYS */;
DROP TABLE IF EXISTS `rh_nomina`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rh_nomina` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `empleado_id` bigint(20) NOT NULL,
  `periodo_inicio` date NOT NULL,
  `periodo_fin` date NOT NULL,
  `sueldo_base` decimal(10,2) NOT NULL,
  `percepciones` decimal(10,2) NOT NULL,
  `deducciones` decimal(10,2) NOT NULL,
  `neto` decimal(10,2) NOT NULL,
  `fecha_pago` date NOT NULL,
  `estatus` varchar(12) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_nomina` (`empleado_id`,`periodo_inicio`),
  CONSTRAINT `rh_nomina_ibfk_1` FOREIGN KEY (`empleado_id`) REFERENCES `rh_empleado` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=21 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `rh_nomina` DISABLE KEYS */;
INSERT INTO `rh_nomina` VALUES
(1,1,'2026-11-01','2026-11-15',19000.00,950.00,2280.00,17670.00,'2026-11-15','pagada'),
(2,1,'2026-11-16','2026-11-30',19000.00,950.00,2280.00,17670.00,'2026-11-30','pagada'),
(3,2,'2026-11-01','2026-11-15',11000.00,550.00,1320.00,10230.00,'2026-11-15','pagada'),
(4,2,'2026-11-16','2026-11-30',11000.00,550.00,1320.00,10230.00,'2026-11-30','pagada'),
(5,3,'2026-11-01','2026-11-15',9250.00,462.50,1110.00,8602.50,'2026-11-15','pagada'),
(6,3,'2026-11-16','2026-11-30',9250.00,462.50,1110.00,8602.50,'2026-11-30','pagada'),
(7,4,'2026-11-01','2026-11-15',12000.00,600.00,1440.00,11160.00,'2026-11-15','pagada'),
(8,4,'2026-11-16','2026-11-30',12000.00,600.00,1440.00,11160.00,'2026-11-30','pagada'),
(9,5,'2026-11-01','2026-11-15',16000.00,800.00,1920.00,14880.00,'2026-11-15','pagada'),
(10,5,'2026-11-16','2026-11-30',16000.00,800.00,1920.00,14880.00,'2026-11-30','pagada'),
(11,6,'2026-11-01','2026-11-15',13250.00,662.50,1590.00,12322.50,'2026-11-15','pagada'),
(12,6,'2026-11-16','2026-11-30',13250.00,662.50,1590.00,12322.50,'2026-11-30','pagada'),
(13,7,'2026-11-01','2026-11-15',7750.00,387.50,930.00,7207.50,'2026-11-15','pagada'),
(14,7,'2026-11-16','2026-11-30',7750.00,387.50,930.00,7207.50,'2026-11-30','pagada'),
(15,8,'2026-11-01','2026-11-15',9900.00,495.00,1188.00,9207.00,'2026-11-15','pagada'),
(16,8,'2026-11-16','2026-11-30',9900.00,495.00,1188.00,9207.00,'2026-11-30','pagada'),
(17,9,'2026-11-01','2026-11-15',14500.00,725.00,1740.00,13485.00,'2026-11-15','pagada'),
(18,9,'2026-11-16','2026-11-30',14500.00,725.00,1740.00,13485.00,'2026-11-30','pendiente'),
(19,10,'2026-11-01','2026-11-15',17000.00,850.00,2040.00,15810.00,'2026-11-15','pagada'),
(20,10,'2026-11-16','2026-11-30',17000.00,850.00,2040.00,15810.00,'2026-11-30','pendiente');
/*!40000 ALTER TABLE `rh_nomina` ENABLE KEYS */;
DROP TABLE IF EXISTS `rh_pago`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `rh_pago` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `empleado_id` bigint(20) NOT NULL,
  `concepto` varchar(80) NOT NULL,
  `monto` decimal(10,2) NOT NULL,
  `fecha_pago` date NOT NULL,
  `metodo` varchar(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `empleado_id` (`empleado_id`),
  CONSTRAINT `rh_pago_ibfk_1` FOREIGN KEY (`empleado_id`) REFERENCES `rh_empleado` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

/*!40000 ALTER TABLE `rh_pago` DISABLE KEYS */;
INSERT INTO `rh_pago` VALUES
(1,1,'Bono de desempeño',6000.00,'2026-10-30','Transferencia'),
(2,2,'Pago de horas extra',1850.50,'2026-11-15','Transferencia'),
(3,3,'Prima vacacional',2310.25,'2026-08-14','Transferencia'),
(4,4,'Reembolso de viáticos',980.00,'2026-09-22','Efectivo'),
(5,5,'Bono de proyecto',7500.00,'2026-11-05','Transferencia'),
(6,6,'Pago de horas extra',2640.00,'2026-11-30','Transferencia'),
(7,7,'Vales de despensa',1200.00,'2026-11-01','Transferencia'),
(8,8,'Reembolso de uniforme',650.00,'2026-10-12','Efectivo'),
(9,9,'Prima vacacional',3625.00,'2026-07-18','Cheque'),
(10,10,'Bono de desempeño',5000.00,'2026-10-30','Transferencia');
/*!40000 ALTER TABLE `rh_pago` ENABLE KEYS */;
-- ============================================================
-- Mantenimiento de flota (mant_flota)
-- Tablas propias del departamento. Los modelos van en
-- mant_flota/logica/models.py con managed = False: Django sólo
-- las lee y escribe, nunca las crea ni las migra.
-- El operador de la unidad y el responsable del trabajo salen de
-- rh_empleado, para que coincidan con los datos de Recursos humanos.
-- ============================================================
DROP TABLE IF EXISTS `flota_bitacora`;
DROP TABLE IF EXISTS `flota_movimiento`;
DROP TABLE IF EXISTS `flota_orden_material`;
DROP TABLE IF EXISTS `flota_orden`;
DROP TABLE IF EXISTS `flota_material`;
DROP TABLE IF EXISTS `flota_unidad`;

CREATE TABLE `flota_unidad` (
  `numero_economico` varchar(20) NOT NULL,
  `tipo` varchar(20) NOT NULL,
  `linea` varchar(20) NOT NULL DEFAULT '',
  `modelo` varchar(60) NOT NULL DEFAULT '',
  `estatus` varchar(20) NOT NULL DEFAULT 'disponible',
  `operador_id` bigint(20) DEFAULT NULL,
  `kilometraje` int(10) unsigned NOT NULL DEFAULT 0,
  PRIMARY KEY (`numero_economico`),
  KEY `operador_id` (`operador_id`),
  CONSTRAINT `flota_unidad_ibfk_1` FOREIGN KEY (`operador_id`) REFERENCES `rh_empleado` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `flota_unidad` (`numero_economico`,`tipo`,`linea`,`modelo`,`estatus`,`operador_id`,`kilometraje`) VALUES
('B-118','autobus','6','Volvo 7900','disponible',NULL,96500),
('BI-012','bici','1','Bici urbana','disponible',NULL,0),
('C-045','cabina','4','Nissan NV350','disponible',NULL,48200),
('T-204','tren','3','NM-07','disponible',3,184000),
('T-210','tren','3','NM-07','en_taller',NULL,201500);

CREATE TABLE `flota_material` (
  `clave` varchar(20) NOT NULL,
  `nombre` varchar(80) NOT NULL,
  `unidad` varchar(12) NOT NULL DEFAULT 'pza',
  `existencia` int(11) NOT NULL DEFAULT 0,
  `minimo` int(11) NOT NULL DEFAULT 0,
  `costo_unitario` decimal(10,2) NOT NULL DEFAULT 0.00,
  PRIMARY KEY (`clave`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `flota_material` (`clave`,`nombre`,`unidad`,`existencia`,`minimo`,`costo_unitario`) VALUES
('MAT-001','Balata de freno','pza',8,10,450.00),
('MAT-002','Filtro de aceite','pza',20,5,180.50),
('MAT-003','Aceite hidráulico','litro',4,12,95.00),
('MAT-004','Llanta','pza',6,4,3200.00),
('MAT-005','Kit de válvulas','juego',2,3,1850.00),
('MAT-006','Proyector LED','pza',9,4,780.00);

CREATE TABLE `flota_orden` (
  `folio` varchar(20) NOT NULL,
  `unidad` varchar(20) NOT NULL,
  `origen` varchar(40) NOT NULL DEFAULT '',
  `origen_asunto` varchar(120) NOT NULL DEFAULT '',
  `linea` varchar(20) NOT NULL DEFAULT '',
  `estacion` varchar(60) NOT NULL DEFAULT '',
  `falla` varchar(400) NOT NULL DEFAULT '',
  `medio` varchar(20) NOT NULL DEFAULT '',
  `importancia` varchar(20) NOT NULL DEFAULT '',
  `tipo` varchar(20) NOT NULL DEFAULT '',
  `estatus` varchar(20) NOT NULL DEFAULT 'recibido',
  `responsable_id` bigint(20) DEFAULT NULL,
  `presupuesto` decimal(12,2) NOT NULL DEFAULT 0.00,
  `mano_obra` decimal(12,2) NOT NULL DEFAULT 0.00,
  `fecha_reporte` datetime NOT NULL,
  `fecha_compromiso` date DEFAULT NULL,
  `fecha_entrega` date DEFAULT NULL,
  `notas` varchar(800) NOT NULL DEFAULT '',
  `usuario` varchar(150) NOT NULL DEFAULT '',
  PRIMARY KEY (`folio`),
  KEY `unidad` (`unidad`),
  KEY `responsable_id` (`responsable_id`),
  CONSTRAINT `flota_orden_ibfk_1` FOREIGN KEY (`unidad`) REFERENCES `flota_unidad` (`numero_economico`),
  CONSTRAINT `flota_orden_ibfk_2` FOREIGN KEY (`responsable_id`) REFERENCES `rh_empleado` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `flota_orden` (`folio`,`unidad`,`origen`,`origen_asunto`,`linea`,`estacion`,`falla`,`medio`,`importancia`,`tipo`,`estatus`,`responsable_id`,`presupuesto`,`mano_obra`,`fecha_reporte`,`fecha_compromiso`,`fecha_entrega`,`notas`,`usuario`) VALUES
('FL-2026-0001','T-204','','','3','Hidalgo','Ruido al frenar y balatas al límite','radio','alta','correctivo','entregado',4,8000.00,1200.00,'2026-11-20 09:15:00','2026-11-24','2026-11-25','Se cambió balata y filtro; prueba de frenado satisfactoria.','flota'),
('FL-2026-0002','B-118','','','6','Rosario','Vibración en la suspensión delantera','telefono','media','preventivo','en_proceso',4,4500.00,0.00,'2026-12-01 08:00:00','2026-12-06',NULL,'','flota');

CREATE TABLE `flota_orden_material` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `folio` varchar(20) NOT NULL,
  `clave` varchar(20) NOT NULL,
  `cantidad` int(11) NOT NULL,
  `costo_unitario` decimal(10,2) NOT NULL,
  `total` decimal(12,2) NOT NULL,
  `fecha` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `folio` (`folio`),
  KEY `clave` (`clave`),
  CONSTRAINT `flota_orden_material_ibfk_1` FOREIGN KEY (`folio`) REFERENCES `flota_orden` (`folio`) ON DELETE CASCADE,
  CONSTRAINT `flota_orden_material_ibfk_2` FOREIGN KEY (`clave`) REFERENCES `flota_material` (`clave`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `flota_orden_material` (`id`,`folio`,`clave`,`cantidad`,`costo_unitario`,`total`,`fecha`) VALUES
(1,'FL-2026-0001','MAT-001',2,450.00,900.00,'2026-11-21 10:30:00'),
(2,'FL-2026-0001','MAT-002',1,180.50,180.50,'2026-11-21 10:30:00');

CREATE TABLE `flota_movimiento` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `tipo` varchar(10) NOT NULL,
  `clave` varchar(20) NOT NULL,
  `cantidad` int(11) NOT NULL,
  `costo_unitario` decimal(10,2) NOT NULL,
  `folio` varchar(20) NOT NULL DEFAULT '',
  `usuario` varchar(150) NOT NULL DEFAULT '',
  `fecha` datetime NOT NULL,
  PRIMARY KEY (`id`),
  KEY `clave` (`clave`),
  CONSTRAINT `flota_movimiento_ibfk_1` FOREIGN KEY (`clave`) REFERENCES `flota_material` (`clave`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `flota_movimiento` (`id`,`tipo`,`clave`,`cantidad`,`costo_unitario`,`folio`,`usuario`,`fecha`) VALUES
(1,'salida','MAT-001',2,450.00,'FL-2026-0001','flota','2026-11-21 10:30:00'),
(2,'salida','MAT-002',1,180.50,'FL-2026-0001','flota','2026-11-21 10:30:00');

CREATE TABLE `flota_bitacora` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `folio` varchar(20) NOT NULL,
  `fecha` datetime NOT NULL,
  `usuario` varchar(150) NOT NULL DEFAULT '',
  `estatus` varchar(20) NOT NULL DEFAULT '',
  `nota` varchar(400) NOT NULL DEFAULT '',
  PRIMARY KEY (`id`),
  KEY `folio` (`folio`),
  CONSTRAINT `flota_bitacora_ibfk_1` FOREIGN KEY (`folio`) REFERENCES `flota_orden` (`folio`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

INSERT INTO `flota_bitacora` (`id`,`folio`,`fecha`,`usuario`,`estatus`,`nota`) VALUES
(1,'FL-2026-0001','2026-11-20 09:15:00','flota','recibido','Reporte recibido por radio y abierto como orden de trabajo.'),
(2,'FL-2026-0001','2026-11-20 11:00:00','flota','programado','Se asigna al técnico Miguel Torres Lara.'),
(3,'FL-2026-0001','2026-11-22 16:40:00','flota','terminado','Se cambió la balata; prueba de frenado satisfactoria.'),
(4,'FL-2026-0001','2026-11-25 12:10:00','flota','entregado','Unidad entregada con hoja firmada.'),
(5,'FL-2026-0002','2026-12-01 08:00:00','flota','recibido','Reporte recibido por teléfono y abierto como orden de trabajo.'),
(6,'FL-2026-0002','2026-12-02 09:30:00','flota','en_proceso','Se revisa suspensión; se pide kit de válvulas.');

/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

