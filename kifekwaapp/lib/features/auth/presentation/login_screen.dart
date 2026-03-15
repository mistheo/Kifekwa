import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../core/auth/auth_state_provider.dart';
import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_card.dart';
import '../../../core/widgets/neo_input.dart';
import '../../../router/route_paths.dart';
import '../data/auth_repository_provider.dart';

/// Écran de connexion de l'application Kifekwa.
///
/// Permet à un utilisateur existant de se connecter avec son
/// pseudo et mot de passe. Affiche les erreurs en cas d'échec.
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();
  final _usernameFocusNode = FocusNode();
  final _passwordFocusNode = FocusNode();

  bool _isLoading = false;
  bool _obscurePassword = true;
  String? _errorMessage;

  @override
  void dispose() {
    _usernameController.dispose();
    _passwordController.dispose();
    _usernameFocusNode.dispose();
    _passwordFocusNode.dispose();
    super.dispose();
  }

  /// Valide les champs du formulaire.
  String? _validateForm() {
    final username = _usernameController.text.trim();
    final password = _passwordController.text;

    if (username.isEmpty) {
      return 'Veuillez entrer votre pseudo';
    }
    if (username.length < 3) {
      return 'Le pseudo doit contenir au moins 3 caractères';
    }
    if (password.isEmpty) {
      return 'Veuillez entrer votre mot de passe';
    }
    if (password.length < 8) {
      return 'Le mot de passe doit contenir au moins 8 caractères';
    }

    return null;
  }

  /// Gère la soumission du formulaire de connexion.
  Future<void> _handleLogin() async {
    // Validation locale
    final validationError = _validateForm();
    if (validationError != null) {
      setState(() {
        _errorMessage = validationError;
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final authRepository = ref.read(authRepositoryProvider);
      final response = await authRepository.login(
        identifier: _usernameController.text.trim(),
        password: _passwordController.text,
      );

      // Stocker les tokens et mettre à jour l'état d'auth
      // Le router redirigera automatiquement vers /calendar
      await ref.read(authStateProvider.notifier).setAuthenticated(
            accessToken: response.accessToken,
            refreshToken: response.refreshToken,
          );
    } on DioException catch (e) {
      String errorMessage = 'Une erreur est survenue';

      if (e.response != null) {
        final statusCode = e.response!.statusCode;
        final data = e.response!.data;

        if (statusCode == 401) {
          errorMessage = 'Pseudo ou mot de passe incorrect';
        } else if (statusCode == 422) {
          // Erreur de validation
          if (data is Map && data.containsKey('detail')) {
            final detail = data['detail'];
            if (detail is List && detail.isNotEmpty) {
              errorMessage = detail.first['msg'] ?? errorMessage;
            } else if (detail is String) {
              errorMessage = detail;
            }
          }
        } else if (statusCode == 429) {
          errorMessage = 'Trop de tentatives. Réessayez dans quelques minutes.';
        } else if (data is Map) {
          errorMessage = data['detail'] ?? data['message'] ?? errorMessage;
        }
      } else if (e.type == DioExceptionType.connectionTimeout ||
          e.type == DioExceptionType.receiveTimeout) {
        errorMessage = 'Connexion au serveur impossible. Vérifiez votre connexion.';
      } else if (e.type == DioExceptionType.connectionError) {
        errorMessage = 'Impossible de joindre le serveur.';
      }

      setState(() {
        _errorMessage = errorMessage;
      });
    } catch (e) {
      setState(() {
        _errorMessage = 'Une erreur inattendue est survenue';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.cream,
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(
              horizontal: NeoBrutalTheme.paddingXL,
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                // Logo K? compact (64x64)
                SizedBox(
                  width: 64,
                  height: 64,
                  child: NeoCard(
                    color: AppColors.hotPink,
                    style: NeoCardStyle.elevated,
                    borderWidth: NeoBrutalTheme.borderWidthThick,
                    padding: EdgeInsets.zero,
                    child: Center(
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(
                          'K?',
                          maxLines: 1,
                          style: GoogleFonts.syne(
                            fontSize: 28,
                            fontWeight: FontWeight.w800,
                            color: AppColors.border,
                          ),
                        ),
                      ),
                    ),
                  ),
                ),

                const SizedBox(height: NeoBrutalTheme.paddingXL),

                // Titre "Connexion"
                Text(
                  'Connexion',
                  style: GoogleFonts.syne(
                    fontSize: 26,
                    fontWeight: FontWeight.w700,
                    color: AppColors.border,
                  ),
                ),

                const SizedBox(height: NeoBrutalTheme.paddingS),

                // Sous-titre
                Text(
                  'Bon retour parmi nous',
                  style: GoogleFonts.spaceMono(
                    fontSize: 14,
                    fontWeight: FontWeight.w400,
                    color: AppColors.border.withValues(alpha: 0.7),
                  ),
                ),

                const SizedBox(height: NeoBrutalTheme.paddingXXL),

                // Message d'erreur
                if (_errorMessage != null) ...[
                  NeoCard(
                    color: AppColors.coral,
                    padding: const EdgeInsets.all(NeoBrutalTheme.paddingM),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.error_outline,
                          color: AppColors.border,
                          size: 20,
                        ),
                        const SizedBox(width: NeoBrutalTheme.paddingS),
                        Expanded(
                          child: Text(
                            _errorMessage!,
                            style: GoogleFonts.spaceMono(
                              fontSize: 13,
                              fontWeight: FontWeight.w400,
                              color: AppColors.border,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: NeoBrutalTheme.paddingL),
                ],

                // Champ Pseudo
                NeoInput(
                  label: 'Pseudo',
                  controller: _usernameController,
                  focusNode: _usernameFocusNode,
                  prefixIcon: Icons.person_outline,
                  hintText: 'Entrez votre pseudo',
                  enabled: !_isLoading,
                  textInputAction: TextInputAction.next,
                  onSubmitted: (_) {
                    _passwordFocusNode.requestFocus();
                  },
                ),

                const SizedBox(height: NeoBrutalTheme.paddingL),

                // Champ Mot de passe
                NeoInput(
                  label: 'Mot de passe',
                  controller: _passwordController,
                  focusNode: _passwordFocusNode,
                  prefixIcon: Icons.lock_outline,
                  hintText: 'Entrez votre mot de passe',
                  obscureText: _obscurePassword,
                  enabled: !_isLoading,
                  textInputAction: TextInputAction.done,
                  suffixIcon: _obscurePassword
                      ? Icons.visibility_outlined
                      : Icons.visibility_off_outlined,
                  onSuffixTap: () {
                    setState(() {
                      _obscurePassword = !_obscurePassword;
                    });
                  },
                  onSubmitted: (_) {
                    _handleLogin();
                  },
                ),

                const SizedBox(height: NeoBrutalTheme.paddingXL),

                // Bouton "Se connecter"
                NeoButton(
                  label: _isLoading ? 'Connexion...' : 'Se connecter',
                  color: AppColors.skyBlue,
                  fullWidth: true,
                  enabled: !_isLoading,
                  onPressed: _isLoading ? null : _handleLogin,
                ),

                const SizedBox(height: NeoBrutalTheme.paddingXL),

                // Liens vers inscription et récupération
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Text(
                      'Pas encore de compte?',
                      style: GoogleFonts.spaceMono(
                        fontSize: 13,
                        color: AppColors.border.withValues(alpha: 0.7),
                      ),
                    ),
                    TextButton(
                      onPressed: _isLoading
                          ? null
                          : () => context.go(RoutePaths.register),
                      child: Text(
                        'Inscrivez-vous',
                        style: GoogleFonts.spaceMono(
                          fontSize: 13,
                          fontWeight: FontWeight.w700,
                          color: AppColors.hotPink,
                          decoration: TextDecoration.underline,
                          decorationColor: AppColors.hotPink,
                        ),
                      ),
                    ),
                  ],
                ),

                TextButton(
                  onPressed: _isLoading
                      ? null
                      : () => context.go(RoutePaths.recovery),
                  child: Text(
                    'Code de récupération?',
                    style: GoogleFonts.spaceMono(
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                      color: AppColors.border.withValues(alpha: 0.7),
                      decoration: TextDecoration.underline,
                      decorationColor: AppColors.border.withValues(alpha: 0.7),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
