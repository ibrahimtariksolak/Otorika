/// Web'deki ApiError sinifinin (frontend/src/lib/api.ts) mobil karsiligi.
class ApiException implements Exception {
  final String message;
  final int statusCode;

  const ApiException(this.message, this.statusCode);

  @override
  String toString() => message;
}
