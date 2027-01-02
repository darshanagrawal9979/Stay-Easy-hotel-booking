-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Jan 02, 2027 at 03:31 PM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `stayease_db`
--

-- --------------------------------------------------------

--
-- Table structure for table `admins`
--

CREATE TABLE `admins` (
  `id` int(11) NOT NULL,
  `name` varchar(100) NOT NULL,
  `email` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `admins`
--

INSERT INTO `admins` (`id`, `name`, `email`, `password_hash`, `created_at`) VALUES
(2, 'admin', 'admin@gmail.com', 'scrypt:32768:8:1$obV7OwkJ3D0yRGAD$e87dbce031376b2743d17f9b737689dbf3216d16a3b98e7bca660ddbb07e742ab5377656d39eb56a29f0eb7aaaabe9cb9fa53226c1b4d4bdfd9a2315accb209f', '2026-11-13 05:20:15');

-- --------------------------------------------------------

--
-- Table structure for table `bookings`
--

CREATE TABLE `bookings` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `room_id` int(11) NOT NULL,
  `check_in` date NOT NULL,
  `check_out` date NOT NULL,
  `guests` int(11) NOT NULL DEFAULT 1,
  `total_price` decimal(10,2) NOT NULL,
  `booking_status` enum('pending','confirmed','cancelled','completed') NOT NULL DEFAULT 'pending',
  `payment_status` enum('unpaid','paid','refunded') NOT NULL DEFAULT 'unpaid',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `payment_method` varchar(30) DEFAULT NULL,
  `razorpay_order_id` varchar(100) DEFAULT NULL,
  `razorpay_payment_id` varchar(100) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `bookings`
--

INSERT INTO `bookings` (`id`, `user_id`, `room_id`, `check_in`, `check_out`, `guests`, `total_price`, `booking_status`, `payment_status`, `created_at`, `payment_method`, `razorpay_order_id`, `razorpay_payment_id`) VALUES
(15, 3, 22, '2026-11-18', '2026-11-27', 1, 81000.00, 'confirmed', 'paid', '2026-11-18 10:37:46', 'razorpay', 'order_U1boaZHb0fZ9kS', 'pay_U1bohFsN40NCIq'),
(17, 2, 44, '2026-12-09', '2026-12-11', 1, 32000.00, 'pending', 'paid', '2026-12-02 09:12:47', 'razorpay', 'order_U77mU9O0ARRCmz', 'pay_U77mndEHePnyF2'),
(18, 2, 44, '2026-12-15', '2026-12-17', 1, 32000.00, 'pending', 'paid', '2026-12-14 03:43:08', 'razorpay', 'order_UBmZUzeP13qX9U', 'pay_UBmZhMCY7oGUXQ'),
(19, 2, 43, '2026-12-16', '2026-12-19', 1, 18000.00, 'pending', 'paid', '2026-12-14 06:32:13', 'razorpay', 'order_UBpSD3y9Gvg92T', 'pay_UBpSX6Jv0Dk1Jl');

-- --------------------------------------------------------

--
-- Table structure for table `categories`
--

CREATE TABLE `categories` (
  `id` int(11) NOT NULL,
  `name` varchar(100) NOT NULL,
  `description` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `categories`
--

INSERT INTO `categories` (`id`, `name`, `description`, `created_at`) VALUES
(1, 'Deluxe', NULL, '2026-10-25 05:53:53'),
(2, 'Suite', NULL, '2026-10-25 05:53:53'),
(3, 'Family', NULL, '2026-10-25 05:53:53'),
(4, 'Presidential', NULL, '2026-10-25 05:53:53');

-- --------------------------------------------------------

--
-- Table structure for table `contact_messages`
--

CREATE TABLE `contact_messages` (
  `id` int(11) NOT NULL,
  `name` varchar(100) NOT NULL,
  `email` varchar(254) NOT NULL,
  `subject` varchar(150) NOT NULL,
  `message` text NOT NULL,
  `status` enum('unread','read') DEFAULT 'unread',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `contact_messages`
--

INSERT INTO `contact_messages` (`id`, `name`, `email`, `subject`, `message`, `status`, `created_at`) VALUES
(1, 'swd', 'shrey12@gmail.com', 'wdqefwethr', 'wqdfed', 'unread', '2026-11-18 10:49:30');

-- --------------------------------------------------------

--
-- Table structure for table `reviews`
--

CREATE TABLE `reviews` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `room_id` int(11) DEFAULT NULL,
  `rating` tinyint(4) NOT NULL,
  `comment` text DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ;

-- --------------------------------------------------------

--
-- Table structure for table `rooms`
--

CREATE TABLE `rooms` (
  `id` int(11) NOT NULL,
  `room_name` varchar(100) NOT NULL,
  `room_type` varchar(50) NOT NULL,
  `description` text DEFAULT NULL,
  `price_per_night` decimal(10,2) NOT NULL,
  `capacity` int(11) NOT NULL DEFAULT 2,
  `image` varchar(255) DEFAULT NULL,
  `status` enum('available','maintenance') NOT NULL DEFAULT 'available',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `category_id` int(11) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `rooms`
--

INSERT INTO `rooms` (`id`, `room_name`, `room_type`, `description`, `price_per_night`, `capacity`, `image`, `status`, `created_at`, `category_id`) VALUES
(3, 'Family Comfort Room', 'Family', 'Comfortable room for families and groups.', 5000.00, 4, 'uploads/rooms/76a1beb7fcee45b58de4504d3fa5b934.jpg', 'available', '2026-10-25 05:45:14', 3),
(4, 'Presidential Suite', 'Presidential', 'Premium accommodation with luxury interiors.', 12000.00, 4, 'uploads/rooms/f1cd6ece1e4142779d21a60429ea5ffe.jpg', 'available', '2026-10-25 05:45:14', 4),
(12, 'Business Class Room', 'Deluxe', 'Business-friendly room with workspace and high-speed Wi-Fi.', 6200.00, 2, 'uploads/rooms/d2311a3d7b2b4caeb91364c1bb06853d.jpg', 'available', '2026-11-12 10:46:12', 1),
(15, 'Junior Suite', 'Suite', 'Beautiful junior suite with bedroom and comfortable lounge.', 7000.00, 2, 'uploads/rooms/2b952ec914b24e48ad3754523d1fee53.jpg', 'available', '2026-11-12 10:46:12', 2),
(18, 'Honeymoon Suite', 'Suite', 'Romantic suite specially designed for couples.', 10000.00, 2, 'uploads/rooms/c16401175f434f329f296831ab8c1169.jpg', 'available', '2026-11-12 10:46:12', 2),
(22, 'Family Deluxe Suite', 'Family', 'Family suite with two bedrooms and a shared living area.', 9000.00, 5, 'uploads/rooms/2f4cfea3c78a48a490b36a7cb72d5562.jpg', 'available', '2026-11-12 10:46:12', 3),
(23, 'Connecting Family Room', 'Family', 'Two connected rooms suitable for larger families.', 8500.00, 5, 'uploads/rooms/1d8ad1fcfddb47e59ac8387a27b7369e.jpg', 'available', '2026-11-12 10:46:12', 3),
(24, 'Kids Friendly Room', 'Family', 'Family-friendly accommodation with child-friendly facilities.', 7000.00, 4, 'uploads/rooms/bf516be91dc54285b2003565e4ad8480.jpg', 'available', '2026-11-12 10:46:12', 3),
(26, 'Sea Breeze Suite', 'View Room', 'Premium suite offering panoramic sea views.', 11000.00, 3, 'uploads/rooms/a944a6b695c4466287178bb23bf4abe9.jpg', 'available', '2026-11-12 10:46:12', 2),
(27, 'Sunset View Room', 'View Room', 'Comfortable room with beautiful sunset-facing windows.', 6500.00, 2, 'uploads/rooms/7bc146710b9d4050b69f1312b367356a.jpg', 'available', '2026-11-12 10:46:12', 1),
(29, 'Garden Villa', 'Villa', 'Private villa surrounded by beautiful greenery.', 14000.00, 4, 'uploads/rooms/577c205e2bc6477eb3b4659087ded884.jpg', 'available', '2026-11-12 10:46:12', 3),
(30, 'Private Pool Villa', 'Villa', 'Exclusive villa with a private swimming pool.', 22000.00, 4, 'uploads/rooms/33a4f8963f1b4770b46b41969b2f589e.jpg', 'available', '2026-11-12 10:46:12', 4),
(35, 'Penthouse Suite', 'Penthouse', 'Exclusive penthouse with panoramic city views.', 25000.00, 4, 'uploads/rooms/2bdc8d6fcb6b4fa5bf52847ad6a648e0.jpg', 'available', '2026-11-12 10:46:12', 4),
(37, 'Honeymoon Pool Suite', 'Romantic', 'Romantic suite with a private plunge pool.', 15000.00, 2, 'uploads/rooms/53bd0d2e4c9643aeb0c9ad74360f0254.jpg', 'available', '2026-11-12 10:46:12', 2),
(38, 'Couple Retreat Room', 'Romantic', 'Cozy romantic room with elegant decorations.', 8000.00, 2, 'uploads/rooms/22573c80238941e6bd33b77d63e0935c.png', 'available', '2026-11-12 10:46:12', 1),
(41, 'Single Business Room', 'Business', 'Affordable single room with a dedicated work desk.', 3200.00, 1, 'uploads/rooms/d0d9bb26af91496b889c0fb1dd2f61f0.jpg', 'available', '2026-11-12 10:46:12', 1),
(43, 'Classic Heritage Room', 'Heritage', 'Classic room featuring traditional decorative elements.', 6000.00, 4, 'uploads/rooms/2c4403fd82eb45898a339471aad5691b.jpg', 'available', '2026-11-12 10:46:12', 1),
(44, 'Luxury Jacuzzi Suite', 'Suite', 'Premium suite featuring a private jacuzzi and elegant interiors.', 16000.00, 9, 'uploads/rooms/423498329e214812a1936d23bcd3466e.jpg', 'available', '2026-11-12 10:46:12', 2);

-- --------------------------------------------------------

--
-- Table structure for table `room_images`
--

CREATE TABLE `room_images` (
  `id` int(11) NOT NULL,
  `room_id` int(11) NOT NULL,
  `image_path` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `room_images`
--

INSERT INTO `room_images` (`id`, `room_id`, `image_path`, `created_at`) VALUES
(1, 12, 'images/11.jpg', '2026-11-12 11:20:18'),
(2, 12, 'images/12.jpg', '2026-11-12 11:20:18'),
(3, 12, 'images/13.jpg', '2026-11-12 11:20:18'),
(4, 12, 'uploads/rooms/11.jpg', '2026-11-18 05:43:48'),
(5, 12, 'uploads/rooms/12.jpg', '2026-11-18 05:43:48'),
(6, 12, 'uploads/rooms/13.jpg', '2026-11-18 05:43:48'),
(8, 43, 'uploads/rooms/431.jpg', '2026-11-18 06:11:41'),
(9, 43, 'uploads/rooms/432.jpg', '2026-11-18 06:11:41'),
(10, 43, 'uploads/rooms/433.jpg', '2026-11-18 06:11:41'),
(11, 41, 'uploads/rooms/411.jpg', '2026-11-18 06:16:38'),
(16, 38, 'uploads/rooms/381.png', '2026-11-18 06:38:04'),
(17, 38, 'uploads/rooms/382.png', '2026-11-18 06:38:04'),
(18, 38, 'uploads/rooms/383.png', '2026-11-18 06:38:04'),
(19, 38, 'uploads/rooms/384.png', '2026-11-18 06:38:04'),
(20, 37, 'uploads/rooms/371.jpg', '2026-11-18 06:45:30'),
(21, 37, 'uploads/rooms/372.jpg', '2026-11-18 06:45:30'),
(22, 35, 'uploads/rooms/351.jpg', '2026-11-18 06:56:18'),
(23, 35, 'uploads/rooms/352.jpg', '2026-11-18 06:56:18'),
(24, 30, 'uploads/rooms/301.jpg', '2026-11-18 06:59:34'),
(25, 30, 'uploads/rooms/302.jpg', '2026-11-18 06:59:34'),
(31, 12, 'uploads/rooms/12.jpg', '2026-11-18 10:22:09'),
(32, 12, 'uploads/rooms/11.jpg', '2026-11-18 10:22:09'),
(33, 12, 'uploads/rooms/12.jpg', '2026-11-18 10:22:09'),
(34, 12, 'uploads/rooms/11.jpg', '2026-11-18 10:22:09'),
(35, 12, 'uploads/rooms/12.jpg', '2026-11-18 10:22:09'),
(36, 12, 'uploads/rooms/13.jpg', '2026-11-18 10:22:09'),
(37, 18, 'uploads/rooms/181.jpg', '2026-11-18 10:28:44'),
(38, 18, 'uploads/rooms/182.jpg', '2026-11-18 10:28:44'),
(39, 18, 'uploads/rooms/183.jpg', '2026-11-18 10:28:44'),
(40, 22, 'uploads/rooms/221.jpg', '2026-11-18 10:28:44'),
(41, 22, 'uploads/rooms/222.jpg', '2026-11-18 10:28:44'),
(42, 23, 'uploads/rooms/231.jpg', '2026-11-18 10:28:44'),
(43, 23, 'uploads/rooms/232.jpg', '2026-11-18 10:28:44'),
(44, 24, 'uploads/rooms/241.jpg', '2026-11-18 10:28:44'),
(45, 24, 'uploads/rooms/242.jpg', '2026-11-18 10:28:44'),
(46, 24, 'uploads/rooms/243.jpg', '2026-11-18 10:28:44'),
(47, 26, 'uploads/rooms/261.jpg', '2026-11-18 10:28:44'),
(48, 26, 'uploads/rooms/261.jpg', '2026-11-18 10:28:44'),
(49, 27, 'uploads/rooms/271.jpg', '2026-11-18 10:28:44'),
(50, 27, 'uploads/rooms/272.jpg', '2026-11-18 10:28:44'),
(51, 29, 'uploads/rooms/291.jpg', '2026-11-18 10:28:44'),
(52, 29, 'uploads/rooms/292.jpg', '2026-11-18 10:28:44'),
(53, 4, 'uploads/rooms/41.jpg', '2026-11-18 10:28:44'),
(54, 4, 'uploads/rooms/42.jpg', '2026-11-18 10:28:44'),
(55, 15, 'uploads/rooms/151.jpg', '2026-11-18 10:28:44'),
(56, 3, 'uploads/rooms/31.jpg', '2026-11-18 10:28:44'),
(57, 3, 'uploads/rooms/32.jpg', '2026-11-18 10:28:44');

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `name` varchar(100) NOT NULL,
  `email` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `name`, `email`, `password_hash`, `created_at`) VALUES
(2, 'ripal', 'ripal12@gmail.com', 'scrypt:32768:8:1$kAOxaoZe1gRvSMup$c8d42d10011dc8b0f24027f087528a76bb32d5b67a8cdce1c9edad370434adf4c4c3e151c8980334b620f73aef5210214bd863c710e0b785b0cfc6fecc898574', '2026-11-12 14:28:05'),
(3, 'darshan agrawal', 'darshan@gmail.com', 'scrypt:32768:8:1$MV89X3qVm6A6qcpL$dd67918723fbec7cc1407cebfcc13424e7858b5aca52d9589359f22af9b824e575f60e782ae6449fd65554df0d50f59009ba2743d64dfda9455f445a53b8debd', '2026-11-18 10:33:39');

--
-- Indexes for dumped tables
--

--
-- Indexes for table `admins`
--
ALTER TABLE `admins`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`);

--
-- Indexes for table `bookings`
--
ALTER TABLE `bookings`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_bookings_user` (`user_id`),
  ADD KEY `idx_bookings_room` (`room_id`);

--
-- Indexes for table `categories`
--
ALTER TABLE `categories`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `name` (`name`);

--
-- Indexes for table `contact_messages`
--
ALTER TABLE `contact_messages`
  ADD PRIMARY KEY (`id`);

--
-- Indexes for table `reviews`
--
ALTER TABLE `reviews`
  ADD PRIMARY KEY (`id`),
  ADD KEY `user_id` (`user_id`),
  ADD KEY `room_id` (`room_id`);

--
-- Indexes for table `rooms`
--
ALTER TABLE `rooms`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_rooms_category` (`category_id`);

--
-- Indexes for table `room_images`
--
ALTER TABLE `room_images`
  ADD PRIMARY KEY (`id`),
  ADD KEY `room_id` (`room_id`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `admins`
--
ALTER TABLE `admins`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT for table `bookings`
--
ALTER TABLE `bookings`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=20;

--
-- AUTO_INCREMENT for table `categories`
--
ALTER TABLE `categories`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT for table `contact_messages`
--
ALTER TABLE `contact_messages`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT for table `reviews`
--
ALTER TABLE `reviews`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT for table `rooms`
--
ALTER TABLE `rooms`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=46;

--
-- AUTO_INCREMENT for table `room_images`
--
ALTER TABLE `room_images`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=58;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `bookings`
--
ALTER TABLE `bookings`
  ADD CONSTRAINT `bookings_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`),
  ADD CONSTRAINT `bookings_ibfk_2` FOREIGN KEY (`room_id`) REFERENCES `rooms` (`id`);

--
-- Constraints for table `reviews`
--
ALTER TABLE `reviews`
  ADD CONSTRAINT `reviews_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`),
  ADD CONSTRAINT `reviews_ibfk_2` FOREIGN KEY (`room_id`) REFERENCES `rooms` (`id`);

--
-- Constraints for table `rooms`
--
ALTER TABLE `rooms`
  ADD CONSTRAINT `fk_rooms_category` FOREIGN KEY (`category_id`) REFERENCES `categories` (`id`) ON DELETE SET NULL;

--
-- Constraints for table `room_images`
--
ALTER TABLE `room_images`
  ADD CONSTRAINT `room_images_ibfk_1` FOREIGN KEY (`room_id`) REFERENCES `rooms` (`id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
