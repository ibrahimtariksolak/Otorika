import 'dart:io' show Platform;

import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart' show kIsWeb;

import '../models/chronic_issue.dart';
import '../models/diagnosis_result.dart';
import '../models/dtc.dart';
import '../models/health_passport.dart';
import '../models/maintenance.dart';
import '../models/quick_diagnosis.dart';
import '../models/user.dart';
import '../models/vehicle.dart';
import '../models/vehicle_report.dart';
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

  /// Kismi guncelleme (PATCH). YALNIZCA verilen alanlar degisir.
  ///
  /// Neden `Map` alip her alani ayri parametre yapmiyoruz: backend
  /// `exclude_unset` ile calisiyor, yani gonderilmeyen alan korunur.
  /// Alanlari tek tek opsiyonel parametre yapsaydik "gonderilmedi" ile
  /// "null'a cekilsin" ayrimini kaybederdik ve kullanici sadece kilometre
  /// duzeltirken plakasini silmis olurdu.
  Future<Vehicle> updateVehicle({
    required String id,
    required Map<String, dynamic> changes,
    required String token,
  }) async {
    try {
      final res = await _dio.patch(
        '/vehicles/$id',
        data: changes,
        options: _authOptions(token),
      );
      return Vehicle.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  /// Araci ve ona bagli TUM kayitlari (teshis, bakim, saglik pasaportu) siler.
  Future<void> deleteVehicle(String id, String token) async {
    try {
      await _dio.delete('/vehicles/$id', options: _authOptions(token));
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

  /// Garaja arac eklemeden, girissiz teshis. Token BILEREK gonderilmiyor:
  /// sonuc hicbir hesaba baglanmaz ve sunucuda saklanmaz.
  Future<QuickDiagnosisResult> quickDiagnosis({
    required String brand,
    required String model,
    String? engineCode,
    int? year,
    int? mileageKm,
    required String userDescription,
  }) async {
    try {
      final res = await _dio.post(
        '/diagnosis/quick',
        data: {
          'brand': brand,
          'model': model,
          if (engineCode != null && engineCode.isNotEmpty) 'engine_code': engineCode,
          if (year != null) 'year': year,
          if (mileageKm != null) 'mileage_km': mileageKm,
          'user_description': userDescription,
        },
      );
      return QuickDiagnosisResult.fromJson(res.data as Map<String, dynamic>);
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

  /// Tek bir teshis kaydini siler.
  ///
  /// `vehicle_id` sorgu parametresi olarak gider (yol degil): backend once
  /// aracin sahipligini dogrular, sonra kaydi siler. Baska bir kullanicinin
  /// teshis id'sini bilen biri onu silememeli.
  Future<void> deleteDiagnosis({
    required String vehicleId,
    required String diagnosisId,
    required String token,
  }) async {
    try {
      await _dio.delete(
        '/diagnosis/$diagnosisId',
        queryParameters: {'vehicle_id': vehicleId},
        options: _authOptions(token),
      );
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  /// Aracin TUM teshis gecmisini siler.
  Future<void> clearDiagnoses(String vehicleId, String token) async {
    try {
      await _dio.delete(
        '/diagnosis',
        queryParameters: {'vehicle_id': vehicleId},
        options: _authOptions(token),
      );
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

  /// Satin alma oncesi rapor. Hesap gerektirmez.
  ///
  /// [engineCode] teknik olarak opsiyonel ama gonderilmesi kritik: ayni
  /// modelin farkli motor versiyonlari tamamen farkli kronik ariza yasar,
  /// motor kodu olmadan rapor tum versiyonlarin kayitlarini karistirir.
  ///
  /// [token] opsiyoneldir: rapor hesapsiz da alinabilir, ama token
  /// gonderilirse backend sorguyu kullanicinin gecmisine kaydeder.
  Future<VehicleReport> vehicleReport({
    required String brand,
    required String model,
    String? engineCode,
    int? year,
    int? mileageKm,
    String? token,
  }) async {
    try {
      final res = await _dio.get(
        '/vehicle-report',
        queryParameters: {
          'brand': brand,
          'model': model,
          if (engineCode != null && engineCode.isNotEmpty) 'engine_code': engineCode,
          if (year != null) 'year': year,
          if (mileageKm != null) 'mileage_km': mileageKm,
        },
        options: _authOptions(token),
      );
      return VehicleReport.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  // --- Sorgulama gecmisi ---

  Future<List<ReportQuery>> reportQueries(String token) async {
    try {
      final res = await _dio.get('/report-queries', options: _authOptions(token));
      return (res.data as List)
          .map((q) => ReportQuery.fromJson(q as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<void> deleteReportQuery(String id, String token) async {
    try {
      await _dio.delete('/report-queries/$id', options: _authOptions(token));
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<void> clearReportQueries(String token) async {
    try {
      await _dio.delete('/report-queries', options: _authOptions(token));
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  // --- Bakim / gider takibi ---

  Future<List<MaintenanceRecord>> maintenanceRecords(String vehicleId, String token) async {
    try {
      final res = await _dio.get(
        '/vehicles/$vehicleId/maintenance',
        options: _authOptions(token),
      );
      return (res.data as List)
          .map((r) => MaintenanceRecord.fromJson(r as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<MaintenanceSummary> maintenanceSummary(String vehicleId, String token) async {
    try {
      final res = await _dio.get(
        '/vehicles/$vehicleId/maintenance/summary',
        options: _authOptions(token),
      );
      return MaintenanceSummary.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<MaintenanceRecord> createMaintenanceRecord({
    required String vehicleId,
    required String type,
    required String title,
    required DateTime performedOn,
    int? mileageKm,
    double? costTry,
    String? serviceName,
    String? notes,
    required String token,
  }) async {
    try {
      final res = await _dio.post(
        '/vehicles/$vehicleId/maintenance',
        data: {
          'type': type,
          'title': title,
          // Backend `date` bekliyor -- saat kismi gonderilirse 422 doner.
          'performed_on': performedOn.toIso8601String().split('T').first,
          if (mileageKm != null) 'mileage_km': mileageKm,
          if (costTry != null) 'cost_try': costTry,
          if (serviceName != null && serviceName.isNotEmpty) 'service_name': serviceName,
          if (notes != null && notes.isNotEmpty) 'notes': notes,
        },
        options: _authOptions(token),
      );
      return MaintenanceRecord.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  /// Kismi guncelleme (PATCH). Bkz. [updateVehicle] -- ayni gerekce:
  /// gonderilmeyen alan korunur, o yuzden degisiklikler Map olarak gelir.
  Future<MaintenanceRecord> updateMaintenanceRecord({
    required String vehicleId,
    required String recordId,
    required Map<String, dynamic> changes,
    required String token,
  }) async {
    try {
      final res = await _dio.patch(
        '/vehicles/$vehicleId/maintenance/$recordId',
        data: changes,
        options: _authOptions(token),
      );
      return MaintenanceRecord.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<void> deleteMaintenanceRecord({
    required String vehicleId,
    required String recordId,
    required String token,
  }) async {
    try {
      await _dio.delete(
        '/vehicles/$vehicleId/maintenance/$recordId',
        options: _authOptions(token),
      );
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  // --- OBD ariza kodu (DTC) ---

  /// Ariza kodunu cozumler. Hesap gerektirmez.
  ///
  /// [brand] verilirse kodun anlami semantik arama sorgusuna cevrilir ve
  /// o araca ait eslesen kronik ariza kayitlari da doner.
  Future<DtcResult> lookupDtc({
    required String code,
    String? brand,
    String? model,
    String? engineCode,
  }) async {
    try {
      final res = await _dio.get('/dtc/$code', queryParameters: {
        if (brand != null && brand.isNotEmpty) 'brand': brand,
        if (model != null && model.isNotEmpty) 'model': model,
        if (engineCode != null && engineCode.isNotEmpty) 'engine_code': engineCode,
      });
      return DtcResult.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  // --- "Ben de yasadim" onaylari ---

  Future<ConfirmationStats> confirmationStats(String issueId, {String? token}) async {
    try {
      final res = await _dio.get(
        '/chronic-issues/$issueId/confirmations',
        options: _authOptions(token),
      );
      return ConfirmationStats.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<ConfirmationStats> setConfirmation({
    required String issueId,
    required String vote,
    required String token,
  }) async {
    try {
      final res = await _dio.put(
        '/chronic-issues/$issueId/confirmations',
        data: {'vote': vote},
        options: _authOptions(token),
      );
      return ConfirmationStats.fromJson(res.data as Map<String, dynamic>);
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }

  Future<void> removeConfirmation({
    required String issueId,
    required String token,
  }) async {
    try {
      await _dio.delete(
        '/chronic-issues/$issueId/confirmations',
        options: _authOptions(token),
      );
    } on DioException catch (e) {
      throw _mapError(e);
    }
  }
}
