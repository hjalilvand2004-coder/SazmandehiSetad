package ir.sazmandehi.setad.ui.theme

import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.R

/* ---------- پالت Aurora (هماهنگ با نسخه وب) ---------- */
val AuroraBg = Color(0xFF0B0819)
val AuroraSurface = Color(0xFF16112E)
val AuroraSurface2 = Color(0xFF1E1838)
val AuroraBorder = Color(0xFF2D2648)
val AuroraText = Color(0xFFEDE9FE)
val AuroraTextMuted = Color(0xFF9B94B8)
val AuroraPrimary = Color(0xFFA78BFA)
val AuroraPrimaryDark = Color(0xFF7C3AED)
val AuroraPink = Color(0xFFF472B6)
val AuroraBlue = Color(0xFF38BDF8)
val AuroraGreen = Color(0xFF34D399)
val AuroraAmber = Color(0xFFFBBF24)
val AuroraRed = Color(0xFFF87171)
val AuroraTeal = Color(0xFF2DD4BF)

val LightBg = Color(0xFFF4F2FB)
val LightSurface = Color(0xFFFFFFFF)
val LightBorder = Color(0xFFDDD8EC)
val LightText = Color(0xFF17122E)
val LightMuted = Color(0xFF6B6485)

val Vazir = FontFamily(
    Font(R.font.vazir, FontWeight.Normal),
    Font(R.font.vazir, FontWeight.Medium),
    Font(R.font.vazir_bold, FontWeight.Bold),
)

private fun auroraTypography() = Typography(
    headlineLarge = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 28.sp),
    headlineMedium = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 22.sp),
    titleLarge = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 18.sp),
    titleMedium = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 15.sp),
    titleSmall = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 13.sp),
    bodyLarge = TextStyle(fontFamily = Vazir, fontSize = 15.sp),
    bodyMedium = TextStyle(fontFamily = Vazir, fontSize = 13.5.sp),
    bodySmall = TextStyle(fontFamily = Vazir, fontSize = 12.sp),
    labelLarge = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 14.sp),
    labelMedium = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 12.sp),
    labelSmall = TextStyle(fontFamily = Vazir, fontWeight = FontWeight.Bold, fontSize = 11.sp),
)

@Composable
fun SazmandehiTheme(dark: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    val scheme = if (dark) darkColorScheme(
        primary = AuroraPrimary,
        onPrimary = Color.White,
        secondary = AuroraPink,
        tertiary = AuroraBlue,
        background = AuroraBg,
        onBackground = AuroraText,
        surface = AuroraSurface,
        onSurface = AuroraText,
        surfaceVariant = AuroraSurface2,
        onSurfaceVariant = AuroraTextMuted,
        outline = AuroraBorder,
        error = AuroraRed,
    ) else lightColorScheme(
        primary = AuroraPrimaryDark,
        onPrimary = Color.White,
        secondary = Color(0xFFDB2777),
        tertiary = Color(0xFF0284C7),
        background = LightBg,
        onBackground = LightText,
        surface = LightSurface,
        onSurface = LightText,
        surfaceVariant = Color(0xFFEFECF9),
        onSurfaceVariant = LightMuted,
        outline = LightBorder,
        error = Color(0xFFDC2626),
    )
    MaterialTheme(colorScheme = scheme, typography = auroraTypography(), content = content)
}

/** رنگ پس‌زمینه و متن بر اساس تم */
@Composable
fun bgSurface(): Color = MaterialTheme.colorScheme.background

@Composable
fun cardSurface(): Color =
    if (isDark()) AuroraSurface else LightSurface

@Composable
fun cardBorder(): Color =
    if (isDark()) AuroraBorder else LightBorder

@Composable
fun mutedText(): Color = MaterialTheme.colorScheme.onSurfaceVariant

@Composable
fun isDark(): Boolean {
    val context = LocalContext.current
    val mode = context.getSharedPreferences("sazmandehi_session", 0).getString("theme", "dark")
    return if (mode == "light") false else if (mode == "dark") true else isSystemInDarkTheme()
}

/** تشخیص تم با احترام به انتخاب کاربر و نسخه اندروید */
@Composable
fun rememberThemeDark(): Boolean = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) isDark() else isDark()
