package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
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
import ir.sazmandehi.setad.data.EmployeeDto
import ir.sazmandehi.setad.data.KarsanjiDto
import ir.sazmandehi.setad.data.OrgSummaryDto
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

/** منابع انسانی — نمای کارت نیروها + KPI پرشدن + واکشی کارسنجی */
@Composable
fun HrScreen() {
    var summary by remember { mutableStateOf<OrgSummaryDto?>(null) }
    var employees by remember { mutableStateOf<List<EmployeeDto>>(emptyList()) }
    var karsanji by remember { mutableStateOf<KarsanjiDto?>(null) }
    var kBusy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    var okMsg by remember { mutableStateOf("") }
    val scope = rememberCoroutineScope()

    LaunchedEffect(Unit) {
        try {
            summary = Api.client().orgSummary()
            employees = Api.client().employees()
        } catch (e: Exception) { error = Api.humanError(e) }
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
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("منابع انسانی", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
                    Text("${employees.size.fa()} نیرو در تشکیلات", color = Color.White.copy(alpha = 0.85f), fontSize = 12.sp)
                }
                androidx.compose.material3.Surface(
                    onClick = {
                        kBusy = true; error = ""; okMsg = ""
                        scope.launch {
                            try {
                                karsanji = Api.client().karsanjiSync()
                                okMsg = "داده از سامانه کارسنجی واکشی شد"
                            } catch (e: Exception) {
                                error = Api.humanError(e)
                            } finally { kBusy = false }
                        }
                    },
                    shape = RoundedCornerShape(13.dp),
                    color = Color.White.copy(alpha = 0.18f),
                ) {
                    Text(
                        if (kBusy) "⏳ در حال واکشی..." else "🔄 واکشی کارسنجی",
                        color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.sp,
                        modifier = Modifier.padding(horizontal = 12.dp, vertical = 9.dp),
                    )
                }
            }
        }
        Spacer(Modifier.height(12.dp))

        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            if (error.isNotBlank()) NoteBar(error)
            if (okMsg.isNotBlank()) NoteBar(okMsg, isError = false)

            summary?.orgs?.forEach { o ->
                Row(
                    Modifier
                        .fillMaxWidth()
                        .background(cardSurface(), RoundedCornerShape(16.dp))
                        .border(1.dp, cardBorder(), RoundedCornerShape(16.dp))
                        .padding(13.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                        Text(o.orgName, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                        Spacer(Modifier.height(6.dp))
                        FillBar(o.fillPct, if (o.fillPct >= 90) AuroraGreen else AuroraAmber)
                    }
                    Column(horizontalAlignment = Alignment.End) {
                        Text("${o.fillPct.fa()}٪", color = if (o.fillPct >= 90) AuroraGreen else AuroraAmber, fontWeight = FontWeight.ExtraBold, fontSize = 17.sp)
                        Text("${o.active.fa()}/${o.authorized.fa()} — کمبود ${o.vacancy.fa()}", fontSize = 10.5.sp, color = mutedText())
                    }
                }
            }

            karsanji?.let { k ->
                AuroraCard {
                    Text("📡 نتیجه واکشی کارسنجی", fontWeight = FontWeight.Bold, color = AuroraPrimary, fontSize = 13.sp)
                    Text(k.source, fontSize = 10.5.sp, color = mutedText())
                    k.orgs.forEach { o ->
                        Text("• ${o.orgName}: کمبود ${o.vacancy.fa()} نفر" +
                            (o.units.firstOrNull()?.let { " — بیشترین کمبود: ${it.unit}" } ?: " (بدون کمبود)"),
                            fontSize = 12.sp, modifier = Modifier.padding(top = 4.dp))
                    }
                }
            }

            Text("ترکیب نیرو به‌تفکیک واحد (۱۰ واحد نخست)", style = MaterialTheme.typography.titleMedium)
            summary?.units?.take(10)?.forEach { u ->
                Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                    Text(u.unit, fontSize = 11.5.sp, modifier = Modifier.width(120.dp), maxLines = 1)
                    Box(
                        Modifier
                            .weight(1f)
                            .height(8.dp)
                            .background(mutedText().copy(alpha = 0.15f), RoundedCornerShape(99.dp)),
                    ) {
                        Box(
                            Modifier
                                .fillMaxWidth(if (u.authorized > 0) (u.employeesActive.toFloat() / u.authorized).coerceIn(0f, 1f) else 0f)
                                .fillMaxHeight()
                                .background(Brush.horizontalGradient(listOf(AuroraPrimaryDark, AuroraPink)), RoundedCornerShape(99.dp)),
                        )
                    }
                    Text("${u.employeesActive.fa()}/${u.authorized.fa()}", fontSize = 10.5.sp, color = mutedText(), modifier = Modifier.padding(start = 7.dp))
                }
            }
        }

        Spacer(Modifier.height(12.dp))
        Text("👥 فهرست نیروها", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(horizontal = 16.dp))
        Spacer(Modifier.height(8.dp))
        LazyColumn(contentPadding = PaddingValues(horizontal = 14.dp, vertical = 4.dp)) {
            items(employees, key = { it.id }) { e ->
                EmployeeCard(e)
                Spacer(Modifier.height(8.dp))
            }
            if (employees.isEmpty()) item { EmptyBox("نیرویی ثبت نشده است") }
        }
    }
}

@Composable
private fun EmployeeCard(e: EmployeeDto) {
    Row(
        Modifier
            .fillMaxWidth()
            .background(cardSurface(), RoundedCornerShape(15.dp))
            .border(1.dp, cardBorder(), RoundedCornerShape(15.dp))
            .padding(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            Modifier
                .size(40.dp)
                .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPink)), RoundedCornerShape(13.dp)),
            contentAlignment = Alignment.Center,
        ) {
            Text(e.fullName.trim().take(1), color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp)
        }
        Spacer(Modifier.width(10.dp))
        Column(Modifier.weight(1f)) {
            Text(e.fullName, fontWeight = FontWeight.Bold, fontSize = 13.sp, maxLines = 1)
            Text("کد پرسنلی: ${e.personnelCode.ifBlank { "—" }} — ${e.orgUnitName ?: "بدون واحد"}", fontSize = 10.5.sp, color = mutedText(), maxLines = 1)
            Text("💼 ${e.positionTitle ?: e.jobTitle ?: "—"} — 📅 ${e.hireDate.ifBlank { "—" }}", fontSize = 10.5.sp, color = mutedText(), maxLines = 1)
        }
        Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(4.dp)) {
            StatusBadge(e.statusLabel, when (e.status) {
                "ACTIVE" -> AuroraGreen; "LEAVE" -> AuroraAmber; else -> AuroraRed
            })
            StatusBadge(e.employmentTypeLabel, AuroraBlue)
        }
    }
}
