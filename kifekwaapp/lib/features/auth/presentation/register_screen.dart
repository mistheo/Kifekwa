import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/neo_brutal_theme.dart';
import '../../../core/widgets/neo_button.dart';
import '../../../core/widgets/neo_card.dart';
import '../../../core/widgets/neo_input.dart';
import '../../../router/route_paths.dart';
import '../data/auth_repository_provider.dart';
import '../data/models/register_response.dart';

/// Écran d'inscription de l'application Kifekwa.
///
/// Comprend deux étapes :
/// - Étape 1 : Formulaire avec pseudo, nom d'affichage et mot de passe
/// - Étape 2 : Affichage du code de récupération à sauvegarder
class RegisterScreen extends ConsumerStatefulWidget {
  const RegisterScreen({super.key});

  @override
  ConsumerState<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends ConsumerState<RegisterScreen> {
  final _usernameController = TextEditingController();
  final _displayNameController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();

  final _usernameFocusNode = FocusNode();
  final _displayNameFocusNode = FocusNode();
  final _passwordFocusNode = FocusNode();
  final _confirmPasswordFocusNode = FocusNode();

  bool _isLoading = false;
  bool _obscurePassword = true;
  bool _obscureConfirmPassword = true;
  String? _errorMessage;

  // État de l'écran : step 1 (formulaire) ou step 2 (code de récupération)
  int _currentStep = 1;
  RegisterResponse? _registerResponse;

  @override
  void dispose() {
    _usernameController.dispose();
    _displayNameController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    _usernameFocusNode.dispose();
    _displayNameFocusNode.dispose();
    _passwordFocusNode.dispose();
    _confirmPasswordFocusNode.dispose();
    super.dispose();
  }

  /// Valide les champs du formulaire.
  String? _validateForm() {
    final username = _usernameController.text.trim();
    final password = _passwordController.text;
    final confirmPassword = _confirmPasswordController.text;

    if (username.isEmpty) {
      return 'Veuillez entrer un pseudo';
    }
    if (username.length < 3) {
      return 'Le pseudo doit contenir au moins 3 caractères';
    }
    if (username.length > 30) {
      return 'Le pseudo ne peut pas dépasser 30 caractères';
    }
    if (!RegExp(r'^[a-zA-Z0-9_]+$').hasMatch(username)) {
      return 'Le pseudo ne peut contenir que des lettres, chiffres et underscores';
    }
    if (password.isEmpty) {
      return 'Veuillez entrer un mot de passe';
    }
    if (password.length < 8) {
      return 'Le mot de passe doit contenir au moins 8 caractères';
    }
    if (confirmPassword != password) {
      return 'Les mots de passe ne correspondent pas';
    }

    return null;
  }

  /// Gère la soumission du formulaire d'inscription.
  Future<void> _handleRegister() async {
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
      final response = await authRepository.register(
        username: _usernameController.text.trim(),
        password: _passwordController.text,
        displayName: _displayNameController.text.trim().isNotEmpty
            ? _displayNameController.text.trim()
            : null,
      );

      // Passer à l'étape 2 avec le code de récupération
      setState(() {
        _registerResponse = response;
        _currentStep = 2;
      });
    } on DioException catch (e) {
      String errorMessage = 'Une erreur est survenue';

      if (e.response != null) {
        final statusCode = e.response!.statusCode;
        final data = e.response!.data;

        if (statusCode == 409) {
          errorMessage = 'Ce pseudo est déjà utilisé';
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
        errorMessage =
            'Connexion au serveur impossible. Vérifiez votre connexion.';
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

  /// Copie le code de récupération dans le presse-papier.
  Future<void> _copyRecoveryCode() async {
    if (_registerResponse != null) {
      await Clipboard.setData(
        ClipboardData(text: _registerResponse!.recoveryCode),
      );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              'Code copié dans le presse-papier',
              style: GoogleFonts.spaceMono(
                fontSize: 14,
                color: AppColors.border,
              ),
            ),
            backgroundColor: AppColors.mint,
            behavior: SnackBarBehavior.floating,
            shape: RoundedRectangleBorder(
              borderRadius: NeoBrutalTheme.radiusMedium,
              side: const BorderSide(
                color: AppColors.border,
                width: NeoBrutalTheme.borderWidth,
              ),
            ),
          ),
        );
      }
    }
  }

  /// Confirme que l'utilisateur a noté le code et retourne au login.
  void _handleCodeConfirmed() {
    context.go(RoutePaths.login);
  }

  /// Gère le bouton retour selon l'étape actuelle.
  void _handleBack() {
    if (_currentStep == 2) {
      // Sur l'étape 2, on peut revenir à l'étape 1 mais le compte est déjà créé
      // donc on retourne directement au login
      context.go(RoutePaths.login);
    } else {
      context.go(RoutePaths.login);
    }
  }

  @override
  Widget build(BuildContext context) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, result) {
        if (!didPop) {
          _handleBack();
        }
      },
      child: Scaffold(
        backgroundColor: AppColors.cream,
        body: SafeArea(
          child: _currentStep == 1 ? _buildStep1() : _buildStep2(),
        ),
      ),
    );
  }

  /// Construit l'étape 1 : formulaire d'inscription.
  Widget _buildStep1() {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingXL,
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Bouton retour
            Align(
              alignment: Alignment.centerLeft,
              child: GestureDetector(
                onTap: _handleBack,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      Icons.arrow_back,
                      color: AppColors.border,
                      size: 20,
                    ),
                    const SizedBox(width: NeoBrutalTheme.paddingS),
                    Text(
                      'Retour',
                      style: GoogleFonts.spaceMono(
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                        color: AppColors.border,
                      ),
                    ),
                  ],
                ),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Logo K? compact (64x64)
            SizedBox(
              width: 64,
              height: 64,
              child: NeoCard(
                color: AppColors.mint,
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

            // Titre "Inscription"
            Text(
              'Inscription',
              style: GoogleFonts.syne(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingS),

            // Sous-titre
            Text(
              'Pas d\'email requis',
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
              hintText: 'Choisissez un pseudo unique',
              enabled: !_isLoading,
              textInputAction: TextInputAction.next,
              onSubmitted: (_) {
                _displayNameFocusNode.requestFocus();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Champ Nom d'affichage (optionnel)
            NeoInput(
              label: 'Nom d\'affichage (optionnel)',
              controller: _displayNameController,
              focusNode: _displayNameFocusNode,
              prefixIcon: Icons.badge_outlined,
              hintText: 'Comment voulez-vous être appelé?',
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
              hintText: 'Minimum 8 caractères',
              obscureText: _obscurePassword,
              enabled: !_isLoading,
              textInputAction: TextInputAction.next,
              suffixIcon: _obscurePassword
                  ? Icons.visibility_outlined
                  : Icons.visibility_off_outlined,
              onSuffixTap: () {
                setState(() {
                  _obscurePassword = !_obscurePassword;
                });
              },
              onSubmitted: (_) {
                _confirmPasswordFocusNode.requestFocus();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Champ Confirmation mot de passe
            NeoInput(
              label: 'Confirmer le mot de passe',
              controller: _confirmPasswordController,
              focusNode: _confirmPasswordFocusNode,
              prefixIcon: Icons.lock_outline,
              hintText: 'Répétez votre mot de passe',
              obscureText: _obscureConfirmPassword,
              enabled: !_isLoading,
              textInputAction: TextInputAction.done,
              suffixIcon: _obscureConfirmPassword
                  ? Icons.visibility_outlined
                  : Icons.visibility_off_outlined,
              onSuffixTap: () {
                setState(() {
                  _obscureConfirmPassword = !_obscureConfirmPassword;
                });
              },
              onSubmitted: (_) {
                _handleRegister();
              },
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Bouton "Créer mon compte"
            NeoButton(
              label: _isLoading ? 'Création...' : 'Créer mon compte',
              color: AppColors.mint,
              fullWidth: true,
              enabled: !_isLoading,
              onPressed: _isLoading ? null : _handleRegister,
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Lien vers connexion
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  'Déjà un compte?',
                  style: GoogleFonts.spaceMono(
                    fontSize: 13,
                    color: AppColors.border.withValues(alpha: 0.7),
                  ),
                ),
                TextButton(
                  onPressed: _isLoading ? null : () => context.go(RoutePaths.login),
                  child: Text(
                    'Connectez-vous',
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
          ],
        ),
      ),
    );
  }

  /// Construit l'étape 2 : affichage du code de récupération.
  Widget _buildStep2() {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(
          horizontal: NeoBrutalTheme.paddingXL,
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            // Icône de succès
            SizedBox(
              width: 72,
              height: 72,
              child: NeoCard(
                color: AppColors.success,
                style: NeoCardStyle.elevated,
                borderWidth: NeoBrutalTheme.borderWidthThick,
                padding: EdgeInsets.zero,
                child: const Center(
                  child: Icon(
                    Icons.check,
                    color: AppColors.border,
                    size: 36,
                  ),
                ),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXL),

            // Titre
            Text(
              'Compte créé !',
              style: GoogleFonts.syne(
                fontSize: 26,
                fontWeight: FontWeight.w700,
                color: AppColors.border,
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingS),

            // Bienvenue
            Text(
              'Bienvenue ${_registerResponse?.username ?? ''} !',
              style: GoogleFonts.spaceMono(
                fontSize: 14,
                fontWeight: FontWeight.w400,
                color: AppColors.border.withValues(alpha: 0.7),
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXXL),

            // NeoCard Warning avec le code de récupération
            NeoCard(
              color: AppColors.warning,
              style: NeoCardStyle.elevated,
              padding: const EdgeInsets.all(NeoBrutalTheme.paddingXL),
              child: Column(
                children: [
                  // Icône d'avertissement
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      const Icon(
                        Icons.warning_amber_rounded,
                        color: AppColors.border,
                        size: 24,
                      ),
                      const SizedBox(width: NeoBrutalTheme.paddingS),
                      Text(
                        'CODE DE RÉCUPÉRATION',
                        style: GoogleFonts.syne(
                          fontSize: 14,
                          fontWeight: FontWeight.w700,
                          color: AppColors.border,
                          letterSpacing: 1.2,
                        ),
                      ),
                    ],
                  ),

                  const SizedBox(height: NeoBrutalTheme.paddingL),

                  // Code de récupération en gros
                  GestureDetector(
                    onTap: _copyRecoveryCode,
                    child: NeoCard(
                      color: AppColors.white,
                      style: NeoCardStyle.standard,
                      padding: const EdgeInsets.symmetric(
                        horizontal: NeoBrutalTheme.paddingXL,
                        vertical: NeoBrutalTheme.paddingL,
                      ),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            _registerResponse?.recoveryCode ?? '----',
                            style: GoogleFonts.spaceMono(
                              fontSize: 28,
                              fontWeight: FontWeight.w700,
                              color: AppColors.border,
                              letterSpacing: 2,
                            ),
                          ),
                          const SizedBox(width: NeoBrutalTheme.paddingM),
                          const Icon(
                            Icons.copy,
                            color: AppColors.border,
                            size: 20,
                          ),
                        ],
                      ),
                    ),
                  ),

                  const SizedBox(height: NeoBrutalTheme.paddingL),

                  // Message d'avertissement
                  Text(
                    'Ce code est affiché UNE SEULE FOIS.\n'
                    'Notez-le précieusement, il vous permettra\n'
                    'de récupérer votre compte en cas d\'oubli\n'
                    'de mot de passe.',
                    textAlign: TextAlign.center,
                    style: GoogleFonts.spaceMono(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                      color: AppColors.border,
                      height: 1.5,
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: NeoBrutalTheme.paddingXXL),

            // Bouton "J'ai noté mon code"
            NeoButton(
              label: 'J\'ai noté mon code',
              color: AppColors.success,
              fullWidth: true,
              onPressed: _handleCodeConfirmed,
            ),

            const SizedBox(height: NeoBrutalTheme.paddingL),

            // Texte d'aide
            Text(
              'Vous pourrez ensuite vous connecter',
              style: GoogleFonts.spaceMono(
                fontSize: 12,
                color: AppColors.border.withValues(alpha: 0.6),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
