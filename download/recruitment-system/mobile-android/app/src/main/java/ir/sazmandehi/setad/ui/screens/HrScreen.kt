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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.EmployeeDto
import ir.sazmandehi.setad.data.KarsanjiDto
import ir.sazmandehi.setad.data.OrgSummaryDto
import ir.sazmandehi.setad.data.OrgTreeDto
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

/** منابع انسانی — تشکیلات (درخت)، خلاصه/کارسنجی و نیروها */
@Composable
fun HrScreen() {
    val scope = rememberCoroutineScope()
    var tree by remember { mutableStateOf<OrgTreeDto?>(null) }
    var summary by remember { mutableStateOf<OrgSummaryDto?>(null) }
    var employees by remember { mutableStateOf<List<EmployeeDto>?>(null) }
    var karsanji by remember { mutableStateOf<KarsanjiDto?>(null) }
    var error by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var tab by remember { mutableStateOf("units") }
    var openOrg by remember { mutableStateOf<String?>(null) }

    fun load() {
        scope.launch {
            error = ""
            try {
                tree = Api.client().orgTree()
                summary = Api.client().orgSummary()
                employees = Api.client().employees()
            } catch (e: Exception) {
                error = Api.humanError(e)
            }
        }
    }
    LaunchedEffect(Unit) { load() }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader("منابع انسانی", subtitle = "تشکیلات، نیروها و تحلیل کمبود نیرو")
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            if (error.isNotBlank()) NoteBar(error)

            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                ChoiceChip("🏢 تشکیلات", tab == "units") { tab = "units" }
                ChoiceChip("👥 نیروها", tab == "employees") { tab = "employees" }
                ChoiceChip("📊 تحلیل", tab == "analysis") { tab = "analysis" }
            }

            val t = tree
            val s = summary
            if (t == null && error.isBlank()) LoadingBox()

            if (tab == "units" && t != null) {
                SectionTitle("🏢 درخت تشکیلات${if (t.canEdit) " (قابل ویرایش در نسخه وب)" else ""}")
                val roots = t.roots
                if (roots.isEmpty()) AuroraCard { EmptyBox("تشکیلاتی ثبت نشده است") }
                roots.forEach { org ->
                    OrgNodeCard(org = org, depth = 0, openOrg = openOrg, setOpen = { openOrg = it })
                }
            }

            if (tab == "employees") {
                val emps = employees ?: emptyList()
                SectionTitle("👥 نیروی انسانی (${emps.size.fa()})")
                if (emps.isEmpty()) AuroraCard { EmptyBox("نیرویی ثبت نشده است") }
                emps.forEach { e ->
                    AuroraCard {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(e.fullName, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                Text("${e.orgUnitName} — ${e.positionTitle.ifBlank { e.jobTitle }}", fontSize = 11.sp, color = mutedText())
                            }
                            StatusBadge(e.statusLabel, statusColor(e.status.takeIf { it.isNotBlank() } ?: "ACTIVE"))
                        }
                    }
                    Spacer(Modifier.height(7.dp))
                }
            }

            if (tab == "analysis" && s != null) {
                val orgs = s.orgs
                SectionTitle("📊 پر کردن ظرفیت به‌تفکیک شرکت")
                orgs.forEach { o ->
                    AuroraCard {
                        Text(o.orgName, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                        Spacer(Modifier.height(6.dp))
                        FillBar(o.fillPct, if (o.fillPct >= 70) AuroraGreen else AuroraAmber)
                        Spacer(Modifier.height(6.dp))
                        Text(
                            "مصوب: ${o.authorized.fa()} — شاغل: ${o.active.fa()} — خلص: ${o.vacancy.fa()} (${o.fillPct.fa()}٪)",
                            fontSize = 11.5.sp, color = mutedText(),
                        )
                    }
                    Spacer(Modifier.height(7.dp))
                }

                Spacer(Modifier.height(4.dp))
                GradientButton(if (busy) "⏳ در حال واکشی..." else "🔄 واکشی کارسنجی", {
                    busy = true
                    scope.launch {
                        try {
                            karsanji = Api.client().karsanjiSync()
                        } catch (e: Exception) {
                            error = Api.humanError(e)
                        } finally { busy = false }
                    }
                }, enabled = !busy)
                karsanji?.let { k ->
                    AuroraCard {
                        Text("📡 نتیجه واکشی کارسنجی", fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
                        Text("وضعیت: ${k.statusLabel()} — ${k.syncedAt.take(16).replace('T', ' ')}", fontSize = 11.sp, color = mutedText())
                        k.orgs.forEach { o ->
                            Spacer(Modifier.height(6.dp))
                            Text("• ${o.orgName}: کمبود ${o.vacancy.fa()} نفر (${o.fillPct.fa()}٪)", fontSize = 12.sp)
                        }
                    }
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
private fun OrgNodeCard(org: ir.sazmandehi.setad.data.OrgUnitDto, depth: Int, openOrg: String?, setOpen: (String?) -> Unit) {
    val key = "${org.id}"
    val expanded = openOrg == key
    Column(
        Modifier
            .padding(start = (depth * 14).dp),
    ) {
        AuroraCard(
            onClick = { setOpen(if (expanded) null else key) },
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(if (expanded) "📂" else "📁", fontSize = 13.sp)
                Spacer(Modifier.width(7.dp))
                Column(Modifier.weight(1f)) {
                    Text(org.name, fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
                    val st = org.stats
                    if (st != null) {
                        Text(
                            "مصوب ${st.authorized.fa()} — شاغل ${st.employeesActive.fa()} — خلص ${st.vacancy.fa()}",
                            fontSize = 10.5.sp, color = mutedText(),
                        )
                    }
                }
                if (org.children.isNotEmpty()) Text(if (expanded) "▲" else "▼", fontSize = 10.sp, color = mutedText())
            }
        }
        if (expanded) {
            org.children.forEach { c -> OrgNodeCard(c, depth + 1, openOrg, setOpen) }
        }
        Spacer(Modifier.height(7.dp))
    }
}

private fun KarsanjiDto.statusLabel(): String = when (status) {
    "SUCCESS" -> "موفق"
    "PARTIAL" -> "جزئی"
    "FAILED" -> "ناموفق"
    else -> status.ifBlank { "—" }
}
