package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.DashboardDto
import ir.sazmandehi.setad.data.RequestSummaryDto
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*

/** کارتابل — اقدامات در انتظار نقش + KPI + معوق‌ها */
@Composable
fun DashboardScreen(refreshKey: Int, onOpenRequest: (Int) -> Unit) {
    val user = Session.user
    var data by remember { mutableStateOf<DashboardDto?>(null) }
    var error by remember { mutableStateOf("") }

    LaunchedEffect(refreshKey) {
        error = ""
        try { data = Api.client().dashboard() } catch (e: Exception) { error = Api.humanError(e) }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader(
            "کارتابل ${user?.fullName.orEmpty()}",
            subtitle = "${user?.roleLabel.orEmpty()} — ${user?.orgName ?: "سطح هلدینگ"}",
        )
        Spacer(Modifier.height(14.dp))
        error.ifBlank { null }?.let { NoteBar(it); Spacer(Modifier.height(10.dp)) }
        val d = data
        if (error.isBlank() && d == null) { LoadingBox() }
        if (d != null) {
            // نوار وضعیت پرونده‌ها
            val counts = d.statusCounts
            Row(
                Modifier.padding(horizontal = 14.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                KpiCard(counts.values.sum().fa(), "کل پرونده‌ها", AuroraPrimary, Modifier.weight(1f))
                KpiCard(d.tasks.size.fa(), "اقدام در انتظار من", AuroraPink, Modifier.weight(1f))
                KpiCard(d.overdue.size.fa(), "مهلت گذشته", AuroraRed, Modifier.weight(1f))
            }
            Spacer(Modifier.height(14.dp))

            // اقدامات در انتظار
            if (d.tasks.isNotEmpty()) {
                Text(
                    "⚡ اقدامات در انتظار شما", style = MaterialTheme.typography.titleMedium,
                    modifier = Modifier.padding(horizontal = 16.dp),
                )
                Spacer(Modifier.height(8.dp))
                d.tasks.forEach { t ->
                    TaskCard(t) { onOpenRequest(t.id) }
                    Spacer(Modifier.height(9.dp))
                }
            } else {
                AuroraCard {
                    Text("✅ اقدام در انتظاری برای شما نیست", style = MaterialTheme.typography.titleMedium)
                    Text("وقتی پرونده‌ای به نوبت نقش شما برسد، همین‌جا با نوار گرادیان نمایش داده می‌شود.", fontSize = 12.sp, color = mutedText(), modifier = Modifier.padding(top = 5.dp))
                }
                Spacer(Modifier.height(14.dp))
            }

            // پرونده‌های معوق
            if (d.overdue.isNotEmpty()) {
                Text(
                    "🚨 پرونده‌های خارج از مهلت یک‌هفته‌ای", color = AuroraRed, fontWeight = FontWeight.Bold,
                    fontSize = 14.sp, modifier = Modifier.padding(horizontal = 16.dp),
                )
                Spacer(Modifier.height(8.dp))
                d.overdue.take(5).forEach { o ->
                    AuroraCard(onClick = { onOpenRequest(o.id) }) {
                        Text(o.subject, fontWeight = FontWeight.Bold, fontSize = 13.sp, maxLines = 2)
                        Text("${o.requestNo} — ${o.companyOrg}", fontSize = 11.sp, color = mutedText())
                        StatusBadge("مهلت گذشته", AuroraRed)
                    }
                    Spacer(Modifier.height(8.dp))
                }
            }

            Spacer(Modifier.height(12.dp))
        }
        Spacer(Modifier.height(20.dp))
    }
}

@Composable
private fun TaskCard(t: RequestSummaryDto, onClick: () -> Unit) {
    Column(
        Modifier
            .fillMaxWidth()
            .background(
                Brush.horizontalGradient(listOf(AuroraPrimary.copy(alpha = 0.14f), AuroraPink.copy(alpha = 0.07f), cardSurface())),
                RoundedCornerShape(16.dp),
            )
            .border(1.dp, AuroraPrimary.copy(alpha = 0.45f), RoundedCornerShape(16.dp))
            .clickable { onClick() }
            .padding(13.dp),
    ) {
        Text(t.action ?: "بررسی پرونده", color = AuroraPrimary, fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
        Spacer(Modifier.height(6.dp))
        Text(t.subject, fontWeight = FontWeight.Bold, fontSize = 14.sp, maxLines = 2)
        Text("${t.requestNo} — ${t.companyOrg}", fontSize = 11.sp, color = mutedText())
        Spacer(Modifier.height(8.dp))
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
            StatusBadge(t.statusLabel, statusColor(t.status))
            if (t.overdue) StatusBadge("⏳ خارج از مهلت", AuroraRed)
            else t.daysLeft?.let { StatusBadge("⏳ ${it.fa()} روز تا مهلت", AuroraAmber) }
            Text("مشاهده پرونده ←", fontSize = 11.sp, color = AuroraBlue)
        }
    }
}
