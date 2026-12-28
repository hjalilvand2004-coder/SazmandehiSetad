package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.DashboardDto
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.data.RequestSummaryDto
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

/** کارتابل — خلاصه وضعیت + شماتیک گردش کار + اقدامات در انتظار */
@Composable
fun DashboardScreen(refreshKey: Int, onOpenRequest: (Int) -> Unit) {
    val scope = rememberCoroutineScope()
    var d by remember { mutableStateOf<DashboardDto?>(null) }
    var error by remember { mutableStateOf("") }

    LaunchedEffect(refreshKey) {
        error = ""
        try { d = Api.client().dashboard() } catch (e: Exception) { error = Api.humanError(e) }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader("کارتابل مدیر", subtitle = "${Session.user?.fullName.orEmpty()} — ${Session.user?.orgName.orEmpty().ifBlank { "منابع انسانی ستاد" }}")
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            if (error.isNotBlank()) NoteBar(error)
            val data = d
            if (data == null && error.isBlank()) LoadingBox()
            if (data != null) {
                val kpi = data.kpi ?: emptyMap()
                // شماتیک گردش کار از وضعیت پرونده‌ها (سازگار با هر نسخه سرور)
                StageSchematic(data.statusCounts)

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    KpiCard((kpi["total_requests"] ?: 0.0).toInt().fa(), "کل درخواست‌ها", AuroraBlue, Modifier.weight(1f))
                    KpiCard((data.tasks ?: emptyList()).size.fa(), "اقدام لازم شما", AuroraPrimary, Modifier.weight(1f))
                    KpiCard((data.overdue ?: emptyList()).size.fa(), "خارج از مهلت", AuroraRed, Modifier.weight(1f))
                    KpiCard((kpi["hired_total"] ?: 0.0).toInt().fa(), "قرار رسمی", AuroraGreen, Modifier.weight(1f))
                }

                SectionTitle("🗂️ اقدامات در انتظار شما")
                val tasks = data.tasks ?: emptyList()
                if (tasks.isEmpty()) {
                    AuroraCard { EmptyBox("در حال حاضر اقدام در انتظاری برای نقش شما وجود ندارد") }
                } else {
                    tasks.forEach { t -> TaskCard(t, onOpenRequest) }
                }

                val overdue = data.overdue ?: emptyList()
                if (overdue.isNotEmpty()) {
                    SectionTitle("⚠️ خارج از مهلت یک‌هفته‌ای تعیین تکلیف")
                    overdue.forEach { t -> TaskCard(t, onOpenRequest) }
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun TaskCard(t: RequestSummaryDto, onOpenRequest: (Int) -> Unit) {
    AuroraCard(onClick = { onOpenRequest(t.id) }) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(t.requestNo, fontWeight = FontWeight.Bold, fontSize = 12.5.sp, color = AuroraPrimary)
                Text(t.companyOrg, fontSize = 11.sp, color = mutedText())
            }
            Column(horizontalAlignment = Alignment.End) {
                StatusBadge(t.statusLabel, statusColor(t.status))
                if (t.overdue) {
                    Spacer(Modifier.height(4.dp))
                    StatusBadge("⏳ خارج از مهلت", AuroraRed)
                } else t.daysLeft?.let {
                    Spacer(Modifier.height(4.dp))
                    StatusBadge("⏳ ${it.toInt().fa()} روز تا مهلت", AuroraAmber)
                }
            }
        }
        Spacer(Modifier.height(7.dp))
        Text(t.subject, fontSize = 12.sp, maxLines = 2)
        t.action?.takeIf { it.isNotBlank() }?.let {
            Spacer(Modifier.height(6.dp))
            Text("⚡ $it", fontSize = 11.5.sp, color = AuroraAmber, fontWeight = FontWeight.Bold)
        }
    }
    Spacer(Modifier.height(8.dp))
}

/** شماتیک ۱۱ گامی گردش کار — خطی با شمارش هر مرحله */
@Composable
fun StageSchematic(counts: Map<String, Int>) {
    val stages = listOf(
        Triple("DRAFT", "ثبت", "📝"),
        Triple("SUBMITTED", "گروه", "📤"),
        Triple("HQ_REVIEW", "ستاد", "🏛️"),
        Triple("PERMITTED", "مجوز", "🪪"),
        Triple("TCG_IN_PROGRESS", "TCG", "🧪"),
        Triple("TCG_RESULTS", "نتایج", "🏁"),
        Triple("COMMITTEE_FINAL", "کمیته ۲", "🏛️"),
        Triple("SECURITY_IN_PROGRESS", "حراست", "🛡️"),
        Triple("SELECTION_IN_PROGRESS", "گزینش", "🔍"),
        Triple("DOCS_SUBMITTED", "مستندات", "📨"),
        Triple("FINALIZED", "قرار رسمی", "✍️"),
    )
    AuroraCard {
        Text("🗺️ شماتیک گردش کار", fontWeight = FontWeight.Bold, fontSize = 12.5.sp, color = AuroraPrimary)
        Spacer(Modifier.height(9.dp))
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            stages.forEach { (s, label, icon) ->
                val c = counts[s] ?: 0
                Column(horizontalAlignment = Alignment.CenterHorizontally, modifier = Modifier.weight(1f)) {
                    Box(
                        Modifier
                            .size(30.dp)
                            .background(
                                if (c > 0) Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPink))
                                else Brush.linearGradient(listOf(mutedText().copy(alpha = 0.14f), mutedText().copy(alpha = 0.14f))),
                                androidx.compose.foundation.shape.RoundedCornerShape(10.dp),
                            ),
                        contentAlignment = Alignment.Center,
                    ) { Text(icon, fontSize = 13.sp) }
                    Spacer(Modifier.height(3.dp))
                    Text(label, fontSize = 8.sp, color = mutedText(), maxLines = 1)
                    if (c > 0) Text(c.fa(), fontSize = 9.sp, fontWeight = FontWeight.ExtraBold, color = AuroraPrimary)
                }
            }
        }
    }
}
