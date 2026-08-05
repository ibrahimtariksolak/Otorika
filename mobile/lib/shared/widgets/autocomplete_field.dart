import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';

/// Web'deki Autocomplete bileseninin (frontend/src/components/ui/Autocomplete.tsx)
/// mobil karsiligi. Flutter'in kendi RawAutocomplete'ini, tema ile tutarli
/// bir gorunume sarmalar; "f" yazinca "Ford, Fiat..." gibi filtrelenmis
/// oneriler alta acilir.
class AutocompleteField extends StatelessWidget {
  final String label;
  final List<String> suggestions;
  final String initialValue;
  final ValueChanged<String> onChanged;
  final bool required;

  /// Kademeli secimde ust seviye bosken alt seviye kapatilir: marka
  /// secilmeden model listesi anlamsizdir ve bos liste kullaniciya hata
  /// gibi gorunur.
  final bool enabled;

  /// Alan kapaliyken gosterilecek yonlendirme ("Once marka secin").
  final String? disabledHint;

  const AutocompleteField({
    super.key,
    required this.label,
    required this.suggestions,
    required this.initialValue,
    required this.onChanged,
    this.required = false,
    this.enabled = true,
    this.disabledHint,
  });

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;
    return RawAutocomplete<String>(
      initialValue: TextEditingValue(text: initialValue),
      // Liste KIRPILMAZ: kullanici aradigi markayi/motoru gorebilmeli.
      // Eskiden ilk 8 kayitla sinirliydi ve "Volkswagen" gibi alfabenin
      // sonundaki markalar hic gorunmuyordu. Uzun listeyi asagidaki
      // ConstrainedBox + kaydirma cozer.
      optionsBuilder: (TextEditingValue value) {
        if (value.text.trim().isEmpty) return suggestions;
        final query = value.text.toLowerCase();
        final starts = suggestions.where((s) => s.toLowerCase().startsWith(query));
        final contains = suggestions.where(
          (s) => !s.toLowerCase().startsWith(query) && s.toLowerCase().contains(query),
        );
        return [...starts, ...contains];
      },
      onSelected: onChanged,
      fieldViewBuilder: (context, controller, focusNode, onFieldSubmitted) {
        // Metin varken bir "temizle" ikonu gösterilsin diye controller
        // dinlenir -- ValueListenableBuilder, her tuş vuruşunda sadece
        // suffixIcon'u yeniden çizer, tüm alanı değil.
        return ValueListenableBuilder<TextEditingValue>(
          valueListenable: controller,
          builder: (context, value, _) {
            return TextFormField(
              controller: controller,
              focusNode: focusNode,
              enabled: enabled,
              decoration: InputDecoration(
                labelText: required ? '$label *' : label,
                hintText: enabled ? null : disabledHint,
                suffixIcon: value.text.isEmpty
                    ? null
                    : IconButton(
                        icon: const Icon(Icons.close_rounded, size: 18),
                        splashRadius: 18,
                        onPressed: () {
                          controller.clear();
                          onChanged('');
                        },
                      ),
              ),
              validator: required
                  ? (v) => (v == null || v.trim().isEmpty) ? '$label gerekli' : null
                  : null,
              onChanged: onChanged,
            );
          },
        );
      },
      optionsViewBuilder: (context, onSelected, options) {
        return Align(
          alignment: Alignment.topLeft,
          child: Material(
            elevation: 3,
            borderRadius: BorderRadius.circular(10),
            color: Theme.of(context).colorScheme.surface,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxHeight: 280),
              child: ListView.separated(
                shrinkWrap: true,
                padding: const EdgeInsets.symmetric(vertical: 4),
                itemCount: options.length,
                itemBuilder: (context, index) {
                  final option = options.elementAt(index);
                  return InkWell(
                    onTap: () => onSelected(option),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                      child: Text(option),
                    ),
                  );
                },
                separatorBuilder: (_, __) => Divider(height: 1, color: colors.border),
              ),
            ),
          ),
        );
      },
    );
  }
}
