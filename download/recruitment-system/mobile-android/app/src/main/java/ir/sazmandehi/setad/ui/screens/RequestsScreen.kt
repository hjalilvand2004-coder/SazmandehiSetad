package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.RequestSummaryDto
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

/** پیگیری درخواست‌ها — فیلتر وضعیت + کارت پرونده با جایگاه در گردش کار */
@Composable
fun RequestsScreen(refreshKey: Int, isCompany: Boolean, onOpenRequest: (Int) -> Unit, onNewRequest: () -> Unit) {
    val scope = rememberCoroutineScope()
    var items by remember { mutableStateOf<List<RequestSummaryDto>?>(null) }
    var error by remember { mutableStateOf("") }
    var filter by remember { mutableStateOf("all") }
    var q by remember { mutableStateOf("") }

    val TERMINAL = listOf("FINALIZED", "CLOSED", "REJECTED_BY_GROUP", "REJECTED_BY_HQ")

    LaunchedEffect(refreshKey) {
        error = ""
        try { items = Api.client().requests() } catch (e: Exception) { error = Api.humanError(e) }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader("درخواست‌های جذب", subtitle = "مشاهده و پیگیری پرونده‌ها")
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            if (error.isNotBlank()) NoteBar(error)
            val all = items
            if (all == null && error.isBlank()) LoadingBox()
            if (all != null) {
                val counts = all.groupBy { it.status }.mapValues { it.value.size }
                StageSchematic(counts)

                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    ChoiceChip("همه (${all.size.fa()})", filter == "all") { filter = "all" }
                    ChoiceChip("در جریان (${all.count { it.status !in TERMINAL }.fa()})", filter == "active") { filter = "active" }
                    ChoiceChip("پایان‌یافته (${all.count { it.status in TERMINAL }.fa()})", filter == "terminal") { filter = "terminal" }
                    ChoiceChip("خارج از مهلت (${all.count { it.overdue }.fa()})", filter == "overdue") { filter = "overdue" }
                }

                var shown = all
                if (filter == "active") shown = shown.filter { it.status !in TERMINAL }
                if (filter == "terminal") shown = shown.filter { it.status in TERMINAL }
                if (filter == "overdue") shown = shown.filter { it.overdue }
                if (q.isNotBlank()) shown = shown.filter { it.subject.contains(q) || it.companyOrg.contains(q) || it.requestNo.contains(q) }

                if (isCompany) {
                    GradientButton("➕ ثبت درخواست جذب جدید", { onNewRequest() })
                }

                if (shown.isEmpty()) {
                    AuroraCard { EmptyBox("پرونده‌ای با این فیلتر وجود ندارد") }
                }
                shown.forEach { t ->
                    RequestCard(t, onOpenRequest)
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun RequestCard(t: RequestSummaryDto, onOpenRequest: (Int) -> Unit) {
    AuroraCard(onClick = { onOpenRequest(t.id) }) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(t.requestNo, fontWeight = FontWeight.Bold, fontSize = 12.5.sp, color = AuroraPrimary)
                Text("${t.companyOrg} — ${t.positionsCount.fa()} پست / ${t.applicantsCount.fa()} متقاضی", fontSize = 11.sp, color = mutedText())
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
        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(top = 6.dp)) {
            Text(
                "بررسی پرونده ›",
                fontSize = 11.sp,
                fontWeight = FontWeight.Bold,
                color = AuroraBlue,
            )
        }
    }
    Spacer(Modifier.height(8.dp))
}
