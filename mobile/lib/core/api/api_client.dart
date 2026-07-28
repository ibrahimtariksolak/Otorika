import 'dart:io' show Platform;

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart' show kIsWeb;

import '../models/chronic_issue.dart';
import '../models/diagnosis_result.dart';
import '../models/health_passport.dart';
import '../models/user.dart';
import '../models/vehicle.dart';
import 'api_exception.dart';

/// Backend'in /api/v1 sozlesmesiyle birebir ayni uctan (bkz.
/// frontend/src/lib/api.ts) konusan mobil API istemcisi.
///
/// Emulator/gercek cihaz notu: "localhost", Android emulator icinden
/// gelistirme makinesine degil emulator'in kendisine isaret eder. Bu yuzden
/// Android'de varsayilan olarak 10.0.2.2 kullanilir (emulator -> host
/// koprusu). Fiziksel cihazda test icin --dart-define=API_BASE_URL=... ile
/// makinenin LAN IP'sini vermen gerekir (ör. http://192.168.1.23:8000/api/v1).
String _resolveBaseUrl() {
  const override = String.fromEnvironment('API_BASE_URL');
  if (override.isNotEmpty) return override;
  if (!kIsWeb && Platform.isAndroid) return 'http://10.0.2.2:8000/api/v1';
  return 'http://localhost:8000/api/v1';
}

class ApiClient {
  final Dio _dio;

  ApiClient() : _dio = Dio(BaseOptions(baseUrl: _resolveBaseUrl(), connectTimeout: const Duration(seconds: 10)));

  Options _authOptions(String? token) {
    return Options(headers: token != null ? {'Authorization': 'Bearer $token'} : null);
  }

  ApiException _mapError(DioException e) {
    final status = e.response?.statusCode ?? 0;
    final data = e.response?.data;
    String message = e.message ?? 'Bilinmeyen bir hata olustu.';
    if (data is Map && data['detail'] != null) {
      message = data['detail'].toString();
    } else if (status == 0) {
      message = 'Sunucuya ulasilamadi. Backend calisiyor mu, adres dogru mu kontrol et.';
    }
    return ApiException(message, status);
  }

  Future<AppUser> register({
    required String email,
    required String fullName,
    required String password,
  }) async {
    try {
      final res = await _dio.post('/auth/register', data: {
        'email': email,
        'full_name': fullName,
        'password': password,
      });
      return AppUser.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<String> login({required String email, required String password}) async {
    try {
      final res = await _dio.post('/auth/login', data: {'email': email, 'password': password});
      return (res.data as Map<String, dynamic>)['access_token'] as String;
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<AppUser> me(String token) async {
    try {
      final res = await _dio.get('/auth/me', options: _authOptions(token));
      return AppUser.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<List<Vehicle>> listVehicles(String token) async {
    try {
      final res = await _dio.get('/vehicles', options: _authOptions(token));
      return (res.data as List).map((v) => Vehicle.fromJson(v as Map<String, dynamic>)).toList();
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<Vehicle> getVehicle(String id, String token) async {
    try {
      final res = await _dio.get('/vehicles/$id', options: _authOptions(token));
      return Vehicle.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<Vehicle> createVehicle({
    required String brand,
    required String model,
    String? engineCode,
    required int year,
    required int mileageKm,
    String? plate,
    String? vin,
    required String token,
  }) async {
    try {
      final res = await _dio.post(
        '/vehicles',
        data: {
          'brand': brand,
          'model': model,
          if (engineCode != null && engineCode.isNotEmpty) 'engine_code': engineCode,
          'year': year,
          'mileage_km': mileageKm,
          if (plate != null && plate.isNotEmpty) 'plate': plate,
          if (vin != null && vin.isNotEmpty) 'vin': vin,
        },
        options: _authOptions(token),
      );
      return Vehicle.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<DiagnosisResult> createDiagnosis({
    required String vehicleId,
    required String userDescription,
    required String token,
  }) async {
    try {
      final res = await _dio.post(
        '/diagnosis',
        data: {'vehicle_id': vehicleId, 'user_description': userDescription},
        options: _authOptions(token),
      );
      return DiagnosisResult.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<DiagnosisResult> getDiagnosis(String id, String token) async {
    try {
      final res = await _dio.get('/diagnosis/$id', options: _authOptions(token));
      return DiagnosisResult.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<List<DiagnosisResult>> listDiagnoses(String vehicleId, String token) async {
    try {
      final res = await _dio.get(
        '/diagnosis',
        queryParameters: {'vehicle_id': vehicleId},
        options: _authOptions(token),
      );
      return (res.data as List)
          .map((d) => DiagnosisResult.fromJson(d as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<HealthPassport> getHealthPassport(String vehicleId, String token) async {
    try {
      final res = await _dio.get('/health-passport/$vehicleId', options: _authOptions(token));
      return HealthPassport.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<List<ChronicIssue>> searchChronicIssues({
    required String brand,
    required String model,
    String? engineCode,
  }) async {
    try {
      final res = await _dio.get('/chronic-issues/search', queryParameters: {
        'brand': brand,
        'model': model,
        if (engineCode != null && engineCode.isNotEmpty) 'engine_code': engineCode,
      });
      return (res.data as List).map((i) => ChronicIssue.fromJson(i as Map<String, dynamic>)).toList();
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<List<ChronicIssueMatch>> similarChronicIssues({
    required String description,
    String? brand,
    String? model,
    String? engineCode,
  }) async {
    try {
      final res = await _dio.get('/chronic-issues/similar', queryParameters: {
        'description': description,
        if (brand != null && brand.isNotEmpty) 'brand': brand,
        if (model != null && model.isNotEmpty) 'model': model,
        if (engineCode != null && engineCode.isNotEmpty) 'engine_code': engineCode,
      });
      return (res.data as List)
          .map((m) => ChronicIssueMatch.fromJson(m as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }
}
