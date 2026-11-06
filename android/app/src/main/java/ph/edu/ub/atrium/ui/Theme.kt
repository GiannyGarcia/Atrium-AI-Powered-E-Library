package ph.edu.ub.atrium.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import ph.edu.ub.atrium.R

val Ink = Color(0xFF1C1712)
val Muted = Color(0xFF6E655B)
val Paper = Color(0xFFF4EFE6)
val Cream = Color(0xFFFBF7F1)
val Night = Color(0xFF14110E)
val Cinnabar = Color(0xFFD4532B)
val CinnabarDeep = Color(0xFFB84320)
val Line = Color(0xFFD9CFC0)
val LineStrong = Color(0xFFC4B7A4)

val Fraunces = FontFamily(
    Font(R.font.fraunces_medium, FontWeight.Medium, FontStyle.Normal),
    Font(R.font.fraunces_medium_italic, FontWeight.Medium, FontStyle.Italic),
)

val Sora = FontFamily(
    Font(R.font.sora_regular, FontWeight.Normal),
    Font(R.font.sora_medium, FontWeight.Medium),
    Font(R.font.sora_semibold, FontWeight.SemiBold),
)

private val Colors = lightColorScheme(
    primary = Cinnabar,
    onPrimary = Cream,
    background = Paper,
    onBackground = Ink,
    surface = Cream,
    onSurface = Ink,
    error = Cinnabar,
)

private val Type = Typography(
    headlineLarge = TextStyle(fontFamily = Fraunces, fontWeight = FontWeight.Medium, fontStyle = FontStyle.Italic, fontSize = 40.sp, color = Ink),
    bodyLarge = TextStyle(fontFamily = Sora, fontSize = 16.sp, color = Ink),
    bodyMedium = TextStyle(fontFamily = Sora, fontSize = 14.sp, color = Muted),
    labelLarge = TextStyle(fontFamily = Sora, fontWeight = FontWeight.SemiBold, fontSize = 12.sp),
)

@Composable
fun AtriumTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = Colors, typography = Type, content = content)
}
