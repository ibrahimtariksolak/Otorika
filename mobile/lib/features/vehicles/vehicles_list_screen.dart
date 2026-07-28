import 'package:flutter/material.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/providers/vehicle_provider.dart';
import '../../shared/widgets/empty_state.dart';
import '../../shared/widgets/inline_error.dart';

class VehiclesListScreen extends ConsumerWidget {
  const VehiclesListScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final vehiclesAsync = ref.watch(vehiclesProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Araçlarım')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => context.push('/vehicles/new'),
        icon: const Icon(Icons.add_rounded),
        label: const Text('Araç ekle'),
      ),
      body: RefreshIndicator(
        onRefresh: () => ref.read(vehiclesProvider.notifier).refresh(),
        child: vehiclesAsync.when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (err, _) => ListView(
            children: [
              const SizedBox(height: 40),
              InlineError(
                message: InlineError.friendly(err),
                onRetry: () => ref.read(vehiclesProvider.notifier).refresh(),
              ),
            ],
          ),
          data: (vehicles) {
            if (vehicles.isEmpty) {
              return ListView(
                padding: const EdgeInsets.symmetric(horizontal: 20),
                children: const [
                  SizedBox(height: 60),
                  EmptyState(
                    icon: Icons.directions_car_outlined,
                    title: 'Henüz bir araç eklemedin',
                    subtitle:
                        'AI destekli teşhis ve sağlık pasaportu için önce bir araç eklemen gerekiyor.',
                  ),
                ],
              );
            }
            return ListView.builder(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 90),
              itemCount: vehicles.length,
              itemBuilder: (context, index) {
                final v = vehicles[index];
                return Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Card(
                    child: ListTile(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
                      title: Text('${v.brand} ${v.model}',
                          style: const TextStyle(fontWeight: FontWeight.w600)),
                      subtitle: Text(
                        '${v.year} · ${v.mileageKm} km${v.engineCode != null ? ' · ${v.engineCode}' : ''}',
                      ),
                      trailing: const Icon(Icons.chevron_right_rounded),
                      onTap: () => context.push('/vehicles/${v.id}'),
                    ),
                  ).animate().fadeIn(duration: 250.ms, delay: (index * 40).ms),
                );
              },
            );
          },
        ),
      ),
    );
  }
}
