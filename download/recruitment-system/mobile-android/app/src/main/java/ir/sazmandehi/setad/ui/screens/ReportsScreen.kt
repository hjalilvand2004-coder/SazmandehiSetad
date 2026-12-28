package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.ReportCatalogItem
import ir.sazmandehi.setad.data.ReportEnvelope
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*

/** گزارش‌های مدیریتی — هر گزارش با KPI و ردیف‌های کلیدی */
@Composable
fun ReportsScreen() {
    var catalog by remember { mutableStateOf<List<ReportCatalogItem>>(emptyList()) }
    var current by remember { mutableStateOf("") }
    var data by remember { mutableStateOf<ReportEnvelope?>(null) }
    var error by remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        try {
            catalog = Api.client().reportCatalog()
            if (catalog.isNotEmpty()) current = catalog.first().id
        } catch (e: Exception) { error = Api.humanError(e) }
    }
    LaunchedEffect(current) {
        if (current.isBlank()) return@LaunchedEffect
        error = ""; data = null
        try { data = Api.client().report(current) } catch (e: Exception) { error = Api.humanError(e) }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface()),
    ) {
        Column(
            Modifier
                .fillMaxWidth()
                .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)))
                .padding(16.dp),
        ) {
            Text("گزارش‌های مدیریتی", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                catalog.forEach { c ->
                    ChoiceChip(c.title, current == c.id, accent = Color.White.copy(alpha = 0.9f)) { current = c.id }
                }
            }
        }
        Spacer(Modifier.height(12.dp))
        if (error.isNotBlank()) { Box(Modifier.padding(horizontal = 14.dp)) { NoteBar(error) }; Spacer(Modifier.height(10.dp)) }
        if (data == null && error.isBlank()) LoadingBox()

        val d = data
        if (d != null) {
            Column(
                Modifier
                    .fillMaxSize()
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 14.dp),
                verticalArrangement = Arrangement.spacedBy(11.dp),
            ) {
                AuroraCard {
                    Text(d.title, style = MaterialTheme.typography.titleMedium)
                    Text(d.definition, fontSize = 11.5.sp, color = mutedText(), lineHeight = 19.sp, modifier = Modifier.padding(top = 4.dp))
                }
                ReportBody(d)
                Spacer(Modifier.height(22.dp))
            }
        }
    }
}

/** رندر دیتای گزارش به‌صورت سازگار با هر ۶ گزارش */
@Composable
private fun ReportBody(d: ReportEnvelope) {
    val data = d.data

    // KPI های عددی بالای هر گزارش
    val kpis = listOf(
        Triple("total_requests", "کل پرونده‌ها", AuroraPrimary),
        Triple("on_time_pct", "تعیین‌تکلیف در مهلت ٪", AuroraGreen),
        Triple("requested_sum", "درخواستی", AuroraBlue),
        Triple("approved_sum", "مجاز", AuroraTeal),
        Triple("hired_sum", "مصرف‌شده", AuroraGreen),
        Triple("remaining_sum", "باقی‌مانده", AuroraAmber),
        Triple("total_applicants", "کل متقاضیان", AuroraPink),
        Triple("conversion_pct", "نرخ تبدیل ٪", AuroraPrimary),
        Triple("awaiting_security", "صف حراست", Color(0xFFFB923C)),
        Triple("awaiting_selection", "صف گزینش", AuroraGreen),
        Triple("avg_days", "میانگین روز", AuroraBlue),
        Triple("deadline_days", "مهلت (روز)", AuroraAmber),
    ).filter { data[it.first] != null }

    if (kpis.isNotEmpty()) {
        kpis.chunked(3).forEach { chunk ->
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                chunk.forEach { (k, label, color) ->
                    val v = data[k]
                    val txt = when (v) {
                        is Double -> v.fa()
                        is Int -> v.fa()
                        else -> v.toString()
                    }
                    KpiCard(txt, label, color, Modifier.weight(1f))
                }
                repeat(3 - chunk.size) { Spacer(Modifier.weight(1f)) }
            }
        }
        Spacer(Modifier.height(4.dp))
    }

    // steps (قیف جذب / مراحل توقف)
    val steps = data["steps"] as? List<Map<String, Any?>>
    if (!steps.isNullOrEmpty()) {
        AuroraCard {
            Text("نمودار پله‌ها", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(8.dp))
            val maxV = steps.mapNotNull { (it["count"] as? Number)?.toDouble() }.maxOrNull() ?: 1.0
            steps.forEach { s ->
                val label = (s["label"] as? String).orEmpty()
                val count = (s["count"] as? Number)?.toDouble() ?: 0.0
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 4.dp)) {
                    Text(label, fontSize = 11.5.sp, modifier = Modifier.width(150.dp), maxLines = 1)
                    Box(
                        Modifier
                            .weight(1f)
                            .height(9.dp)
                            .background(mutedText().copy(alpha = 0.15f), RoundedCornerShape(99.dp)),
                    ) {
                        Box(
                            Modifier
                                .fillMaxWidth((count / maxV).toFloat().coerceIn(0.02f, 1f))
                                .fillMaxHeight()
                                .background(Brush.horizontalGradient(listOf(AuroraPrimaryDark, AuroraPink)), RoundedCornerShape(99.dp)),
                        )
                    }
                    Text(count.fa(), fontSize = 11.sp, color = mutedText(), modifier = Modifier.padding(start = 7.dp))
                }
            }
        }
    }

    // stages (توقف پرونده‌ها)
    val stages = data["stages"] as? List<Map<String, Any?>>
    if (!stages.isNullOrEmpty()) {
        AuroraCard {
            Text("ریز مراحل", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(7.dp))
            stages.forEach { s ->
                val label = (s["label"] as? String).orEmpty()
                val open = (s["open_count"] as? Number)?.toInt() ?: 0
                val avg = (s["open_avg_days"] as? Number)?.toDouble() ?: 0.0
                if (open > 0 || (s["hist_count"] as? Number)?.toInt() ?: 0 > 0) {
                    Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                        Text(label, fontSize = 12.sp, modifier = Modifier.weight(1f))
                        Text("متوقف: ${open.fa()} • میانگین: ${avg.fa()} روز", fontSize = 11.5.sp, color = mutedText())
                    }
                }
            }
        }
    }

    // by_company
    val byCompany = data["by_company"] as? List<Map<String, Any?>>
    if (!byCompany.isNullOrEmpty()) {
        AuroraCard {
            Text("به تفکیک شرکت", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(7.dp))
            byCompany.forEach { c ->
                val name = (c["company"] as? String).orEmpty()
                val vals = c.entries.filter { it.value is Number && it.key != "company" }
                    .joinToString(" • ") { "${faKey(it.key)}: ${(it.value as Number).let { if (it.toDouble() % 1.0 == 0.0) it.toLong().toString().faNum() else it.toDouble().fa() }}" }
                Text(name, fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
                Text(vals, fontSize = 11.sp, color = mutedText(), modifier = Modifier.padding(top = 2.dp))
                Spacer(Modifier.height(6.dp))
            }
        }
    }

    // rows (ظرفیت شغلی)
    val rows = data["rows"] as? List<Map<String, Any?>>
    if (!rows.isNullOrEmpty()) {
        AuroraCard {
            Text("ردیف‌های شغلی", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(7.dp))
            rows.take(10).forEach { r ->
                val title = (r["job_title"] as? String).orEmpty()
                val approved = (r["approved"] as? Number)?.toInt() ?: 0
                val hired = (r["hired"] as? Number)?.toInt() ?: 0
                val remain = (r["remaining"] as? Number)?.toInt() ?: 0
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 4.dp)) {
                    Text(title, fontSize = 11.5.sp, modifier = Modifier.weight(1f), maxLines = 1)
                    Text("مجاز ${approved.fa()} • مصرف ${hired.fa()} • باقی ${remain.fa()}", fontSize = 10.5.sp, color = mutedText())
                }
            }
        }
    }

    // discrepancies (مغایرت‌ها)
    val disc = data["discrepancies"] as? List<Map<String, Any?>>
    if (!disc.isNullOrEmpty()) {
        AuroraCard {
            Text("کنترل‌های مغایرت‌یابی", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(7.dp))
            disc.forEach { dsc ->
                val count = (dsc["count"] as? Number)?.toInt() ?: 0
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 4.dp)) {
                    Text((dsc["code"] as? String).orEmpty(), fontWeight = FontWeight.Bold, color = if (count > 0) AuroraRed else AuroraGreen, fontSize = 12.sp, modifier = Modifier.width(40.dp))
                    Text((dsc["label"] as? String).orEmpty(), fontSize = 12.sp, modifier = Modifier.weight(1f))
                    Text(count.fa(), fontWeight = FontWeight.Bold, fontSize = 12.sp, color = if (count > 0) AuroraRed else AuroraGreen)
                }
            }
        }
    }

    // pending_overdue (معوق‌ها)
    val overdue = data["pending_overdue"] as? List<Map<String, Any?>>
    if (!overdue.isNullOrEmpty()) {
        AuroraCard {
            Text("🚨 پرونده‌های معوق", style = MaterialTheme.typography.titleMedium, color = AuroraRed)
            overdue.forEach { o ->
                Text(
                    "• ${(o["request_no"] as? String).orEmpty()} — ${(o["subject"] as? String).orEmpty()} (${((o["days_over"] as? Number)?.toDouble() ?: 0.0).fa()} روز تأخیر)",
                    fontSize = 11.5.sp, modifier = Modifier.padding(vertical = 3.dp),
                )
            }
        }
    }

    // exchange_summary (مغایرت‌ها)
    val ex = data["exchange_summary"] as? Map<String, Any?>
    if (ex != null) {
        AuroraCard {
            Text("وضعیت تبادل با راهکاران", style = MaterialTheme.typography.titleMedium)
            Spacer(Modifier.height(6.dp))
            Text(
                "موفق: ${((ex["SUCCESS"] as? Number)?.toInt() ?: 0).fa()} • ناموفق: ${((ex["FAILED"] as? Number)?.toInt() ?: 0).fa()} • در انتظار: ${((ex["PENDING"] as? Number)?.toInt() ?: 0).fa()}",
                fontSize = 12.sp,
            )
        }
    }

    // confidentiality_note
    val note = data["confidentiality_note"] as? String
    if (note != null) {
        Text(note, fontSize = 10.5.sp, color = mutedText(), lineHeight = 17.sp, modifier = Modifier.padding(horizontal = 4.dp))
    }
}

private fun faKey(key: String) = when (key) {
    "requests" -> "پرونده"; "decided" -> "تعیین‌تکلیف"; "on_time" -> "در مهلت"
    "late" -> "خارج از مهلت"; "pending" -> "در انتظار"; "open_total" -> "متوقف"
    "open_avg_days" -> "میانگین روز"; "awaiting_security" -> "صف حراست"; "awaiting_selection" -> "صف گزینش"
    else -> key
}
