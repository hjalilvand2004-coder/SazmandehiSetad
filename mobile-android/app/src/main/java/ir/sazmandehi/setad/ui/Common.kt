package ir.sazmandehi.setad.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.ui.theme.*
import java.util.Locale

/** تبدیل اعداد لاتین به فارسی */
fun String.faNum(): String {
    val fa = "۰۱۲۳۴۵۶۷۸۹"
    return map { if (it.isDigit()) fa[it - '0'] else it }.joinToString("")
}

fun Int.fa(): String = this.toString().faNum()
fun Double.fa(): String =
    String.format(Locale.US, if (this % 1.0 == 0.0) "%.0f" else "%.1f", this).faNum()

/* ---------- کارت پایه با حاشیه Aurora ---------- */
@Composable
fun AuroraCard(
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit,
) {
    Column(
        modifier = modifier
            .fillMaxWidth()
            .background(cardSurface(), RoundedCornerShape(16.dp))
            .border(1.dp, cardBorder(), RoundedCornerShape(16.dp))
            .let { m -> if (onClick != null) m.clickable { onClick() } else m }
            .padding(14.dp),
        content = content,
    )
}

/* ---------- سربرگ گرادیان ---------- */
@Composable
fun GradientHeader(title: String, subtitle: String? = null, trailing: @Composable (() -> Unit)? = null) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .background(
                Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)),
                RoundedCornerShape(bottomStart = 26.dp, bottomEnd = 26.dp),
            )
            .padding(horizontal = 18.dp, vertical = 18.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleLarge, color = Color.White)
            if (subtitle != null) {
                Text(
                    subtitle, style = MaterialTheme.typography.bodySmall,
                    color = Color.White.copy(alpha = 0.85f), maxLines = 2, overflow = TextOverflow.Ellipsis,
                )
            }
        }
        trailing?.invoke()
    }
}

/* ---------- کارت KPI ---------- */
@Composable
fun KpiCard(num: String, label: String, accent: Color = AuroraPrimary, modifier: Modifier = Modifier, sub: String? = null) {
    Column(
        modifier = modifier
            .background(cardSurface(), RoundedCornerShape(16.dp))
            .border(1.dp, cardBorder(), RoundedCornerShape(16.dp))
            .padding(vertical = 12.dp, horizontal = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(num, color = accent, fontWeight = FontWeight.ExtraBold, fontSize = 21.sp)
        Text(label, color = mutedText(), fontSize = 11.sp, textAlign = TextAlign.Center, lineHeight = 15.sp)
        if (sub != null) {
            Text(sub, color = mutedText(), fontSize = 10.sp, textAlign = TextAlign.Center)
        }
    }
}

/* ---------- نشان وضعیت ---------- */
@Composable
fun StatusBadge(label: String, color: Color) {
    Text(
        label,
        color = color,
        fontSize = 10.5.sp,
        fontWeight = FontWeight.Bold,
        modifier = Modifier
            .background(color.copy(alpha = 0.16f), RoundedCornerShape(999.dp))
            .padding(horizontal = 9.dp, vertical = 3.dp),
    )
}

fun statusColor(status: String): Color = when (status) {
    "DRAFT" -> AuroraTextMuted
    "SUBMITTED" -> AuroraAmber
    "HQ_REVIEW" -> AuroraBlue
    "PERMITTED" -> AuroraTeal
    "TCG_IN_PROGRESS" -> Color(0xFF818CF8)
    "TCG_RESULTS" -> AuroraPrimary
    "COMMITTEE_FINAL" -> Color(0xFF22D3EE)
    "SECURITY_IN_PROGRESS" -> Color(0xFFFB923C)
    "SELECTION_IN_PROGRESS" -> Color(0xFFA3E635)
    "DOCS_SUBMITTED" -> AuroraBlue
    "FINALIZED" -> AuroraGreen
    "CLOSED" -> AuroraTextMuted
    else -> AuroraRed // REJECTED_*
}

fun applicantColor(status: String): Color = when (status) {
    "REGISTERED" -> AuroraTextMuted
    "SELECTED" -> AuroraBlue
    "COMMITTEE_APPROVED" -> Color(0xFF22D3EE)
    "SECURITY_CLEARED" -> AuroraTeal
    "SELECTION_CLEARED" -> AuroraGreen
    "HIRED" -> AuroraGreen
    else -> AuroraRed
}

/* ---------- نوار پیشرفت پر شدن ---------- */
@Composable
fun FillBar(pct: Int, accent: Color = AuroraGreen) {
    Box(
        Modifier
            .fillMaxWidth()
            .height(7.dp)
            .background(mutedText().copy(alpha = 0.15f), RoundedCornerShape(99.dp)),
    ) {
        Box(
            Modifier
                .fillMaxWidth(pct.coerceIn(0, 100) / 100f)
                .fillMaxHeight()
                .background(
                    Brush.horizontalGradient(listOf(accent.copy(alpha = 0.65f), accent)),
                    RoundedCornerShape(99.dp),
                ),
        )
    }
}

/* ---------- فیلد ورودی ---------- */
@Composable
fun OutlinedField(
    value: String,
    onValue: (String) -> Unit,
    label: String,
    modifier: Modifier = Modifier,
    hint: String? = null,
    keyboardOptions: androidx.compose.foundation.text.KeyboardOptions = androidx.compose.foundation.text.KeyboardOptions.Default,
    singleLine: Boolean = true,
    minLines: Int = 1,
    visualTransformation: androidx.compose.ui.text.input.VisualTransformation = androidx.compose.ui.text.input.VisualTransformation.None,
    leading: @Composable (() -> Unit)? = null,
) {
    Column(modifier) {
        Text(label, style = MaterialTheme.typography.titleSmall, color = mutedText())
        Spacer(Modifier.height(5.dp))
        OutlinedTextField(
            value = value,
            onValueChange = onValue,
            modifier = Modifier.fillMaxWidth(),
            placeholder = { if (hint != null) Text(hint, color = mutedText().copy(alpha = 0.7f), fontSize = 12.5.sp) },
            singleLine = singleLine,
            minLines = minLines,
            keyboardOptions = keyboardOptions,
            visualTransformation = visualTransformation,
            leadingIcon = leading,
            shape = RoundedCornerShape(13.dp),
            colors = OutlinedTextFieldDefaults.colors(
                focusedBorderColor = AuroraPrimary,
                unfocusedBorderColor = cardBorder(),
                focusedContainerColor = Color.Transparent,
                unfocusedContainerColor = Color.Transparent,
            ),
        )
    }
}

/* ---------- دکمه اصلی گرادیان ---------- */
@Composable
fun GradientButton(text: String, onClick: () -> Unit, enabled: Boolean = true, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(48.dp)
            .background(
                if (enabled) Brush.horizontalGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink))
                else Brush.horizontalGradient(listOf(Color.Gray, Color.Gray)),
                RoundedCornerShape(14.dp),
            )
            .clickable(enabled = enabled) { onClick() },
        contentAlignment = Alignment.Center,
    ) {
        Text(text, color = Color.White, fontWeight = FontWeight.Bold, fontSize = 14.5.sp)
    }
}

/* ---------- پیام خطا / موفقیت ---------- */
@Composable
fun NoteBar(text: String, isError: Boolean = true) {
    if (text.isBlank()) return
    Text(
        text,
        color = if (isError) AuroraRed else AuroraGreen,
        fontSize = 12.5.sp,
        modifier = Modifier
            .fillMaxWidth()
            .background(
                (if (isError) AuroraRed else AuroraGreen).copy(alpha = 0.1f),
                RoundedCornerShape(11.dp),
            )
            .border(1.dp, (if (isError) AuroraRed else AuroraGreen).copy(alpha = 0.35f), RoundedCornerShape(11.dp))
            .padding(horizontal = 12.dp, vertical = 9.dp),
    )
}

@Composable
fun LoadingBox(text: String = "در حال دریافت...") {
    Column(
        Modifier.fillMaxWidth().padding(28.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        CircularProgressIndicator(color = AuroraPrimary, strokeWidth = 3.dp, modifier = Modifier.size(34.dp))
        Spacer(Modifier.height(10.dp))
        Text(text, color = mutedText(), fontSize = 12.5.sp)
    }
}

@Composable
fun EmptyBox(text: String) {
    Text(
        text, color = mutedText(), fontSize = 13.sp, textAlign = TextAlign.Center,
        modifier = Modifier.fillMaxWidth().padding(vertical = 26.dp),
    )
}

/* ---------- انتخابگر ساده (RadioChip) ---------- */
@Composable
fun ChoiceChip(label: String, selected: Boolean, accent: Color = AuroraPrimary, onClick: () -> Unit) {
    Text(
        label,
        color = if (selected) Color.White else mutedText(),
        fontSize = 12.sp,
        fontWeight = FontWeight.Bold,
        modifier = Modifier
            .background(if (selected) accent else mutedText().copy(alpha = 0.08f), RoundedCornerShape(999.dp))
            .border(
                1.dp,
                if (selected) Color.Transparent else cardBorder(),
                RoundedCornerShape(999.dp),
            )
            .clickable { onClick() }
            .padding(horizontal = 13.dp, vertical = 7.dp),
    )
}
