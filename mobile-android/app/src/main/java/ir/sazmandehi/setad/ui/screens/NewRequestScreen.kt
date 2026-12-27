package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.NewPosition
import ir.sazmandehi.setad.data.NewRequest
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch

data class PosRow(
    val orgTitle: String = "", val jobTitle: String = "", val type: String = "EXPERT",
    val count: String = "", val education: String = "", val minExp: String = "", val age: String = "",
)

/** ثبت درخواست جذب جدید — نقش شرکت */
@Composable
fun NewRequestScreen(onBack: () -> Unit, onSaved: () -> Unit) {
    val scope = rememberCoroutineScope()
    var subject by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var structureSize by remember { mutableStateOf("") }
    var separations by remember { mutableStateOf("0") }
    var sepDetail by remember { mutableStateOf("") }
    var rows by remember { mutableStateOf(listOf(PosRow())) }
    var error by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }

    val cap = structureSize.toIntOrNull()?.let { (it * 0.7).toInt() } ?: 0
    val requested = rows.sumOf { it.count.toIntOrNull() ?: 0 }
    fun updateRow(i: Int, transform: (PosRow) -> PosRow) {
        rows = rows.mapIndexed { j, pr -> if (j == i) transform(pr) else pr }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        Column(
            Modifier
                .fillMaxWidth()
                .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)))
                .padding(horizontal = 16.dp, vertical = 14.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("→", color = Color.White, fontSize = 20.sp, modifier = Modifier.clickable { onBack() }.padding(end = 10.dp))
                Column {
                    Text("ثبت درخواست جذب جدید", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp)
                    Text("گام ۱ — مکاتبه شرکت به گروه", color = Color.White.copy(alpha = 0.85f), fontSize = 11.5.sp)
                }
            }
        }
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            if (error.isNotBlank()) NoteBar(error)

            AuroraCard {
                OutlinedField(subject, { subject = it }, "موضوع درخواست *", hint = "جایگزینی نیروهای بازنشسته بخش تولید")
                OutlinedField(description, { description = it }, "توضیحات", singleLine = false, minLines = 3)
                Spacer(Modifier.height(4.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    Box(Modifier.weight(1f)) {
                        OutlinedField(structureSize, { structureSize = it }, "ساختار مصوب ستادی (نفر) *",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                    }
                    Box(Modifier.weight(1f)) {
                        OutlinedField(separations, { separations = it }, "نفرات قطع همکاری",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                    }
                }
                OutlinedField(sepDetail, { sepDetail = it }, "جزئیات قطع همکاری (بازنشستگی/استعفا...)", singleLine = false, minLines = 2)
                if (cap > 0) {
                    Spacer(Modifier.height(6.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                        KpiCard(cap.fa(), "سقف مجاز ۷۰٪", AuroraTeal, Modifier.weight(1f))
                        KpiCard(requested.fa(), "جمع درخواست", if (requested <= cap) AuroraGreen else AuroraRed, Modifier.weight(1f))
                    }
                    if (requested > cap) NoteBar("⚠️ جمع ردیف‌ها از سقف ۷۰٪ بیشتر است؛ کمیته تایید نخواهد کرد")
                }
            }

            Text("📌 ردیف‌های پست سازمانی", style = MaterialTheme.typography.titleMedium)
            rows.forEachIndexed { i, row ->
                AuroraCard {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("ردیف ${(i + 1).fa()}", fontWeight = FontWeight.Bold, color = AuroraPrimary, fontSize = 12.5.sp)
                        Spacer(Modifier.weight(1f))
                        if (rows.size > 1) Text("✕ حذف", color = AuroraRed, fontSize = 12.sp, modifier = Modifier.clickable { rows = rows.filterIndexed { j, _ -> j != i } })
                    }
                    Spacer(Modifier.height(7.dp))
                    OutlinedField(row.orgTitle, { v -> updateRow(i) { pr -> pr.copy(orgTitle = v) } }, "عنوان سازمانی پست *", hint = "کارشناس برق قدرت")
                    OutlinedField(row.jobTitle, { v -> updateRow(i) { pr -> pr.copy(jobTitle = v) } }, "عنوان شغل طبقه‌بندی", hint = "کارشناس برق")
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("نوع شغل:", fontSize = 12.sp)
                        ChoiceChip("کارشناسی", row.type == "EXPERT") { updateRow(i) { pr -> pr.copy(type = "EXPERT") } }
                        ChoiceChip("کارگری", row.type == "WORKER") { updateRow(i) { pr -> pr.copy(type = "WORKER") } }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                        Box(Modifier.weight(1f)) {
                            OutlinedField(row.count, { v -> updateRow(i) { pr -> pr.copy(count = v) } }, "تعداد *",
                                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                        }
                        Box(Modifier.weight(1f)) {
                            OutlinedField(row.minExp, { v -> updateRow(i) { pr -> pr.copy(minExp = v) } }, "حداقل سابقه",
                                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                        }
                    }
                    OutlinedField(row.education, { v -> updateRow(i) { pr -> pr.copy(education = v) } }, "مدرک و رشته تحصیلی", hint = "کارشناسی مهندسی برق")
                    OutlinedField(row.age, { v -> updateRow(i) { pr -> pr.copy(age = v) } }, "محدوده سنی", hint = "حداکثر ۴۰ سال")
                }
                Spacer(Modifier.height(9.dp))
            }
            Text("＋ افزودن ردیف شغلی", color = AuroraBlue, fontWeight = FontWeight.Bold, fontSize = 13.sp,
                modifier = Modifier.clickable { rows = rows + PosRow() })

            GradientButton(
                if (busy) "در حال ثبت..." else "📝 ثبت پیش‌نویس درخواست",
                {
                    if (subject.isBlank() || structureSize.toIntOrNull() == null) { error = "موضوع و ساختار مصوب الزامی است"; return@GradientButton }
                    val validRows: List<PosRow> = rows.filter { it.orgTitle.isNotBlank() && it.count.toIntOrNull() != null }
                    if (validRows.isEmpty()) { error = "حداقل یک ردیف شغلی کامل نیاز است"; return@GradientButton }
                    busy = true; error = ""
                    scope.launch {
                        try {
                            Api.client().createRequest(NewRequest(
                                subject = subject.trim(),
                                description = description.trim(),
                                structure_size = structureSize.toInt(),
                                separations_count = separations.toIntOrNull() ?: 0,
                                separations_detail = sepDetail.trim(),
                                positions = validRows.map {
                                    NewPosition(
                                        org_title = it.orgTitle, job_title = it.jobTitle.ifBlank { it.orgTitle },
                                        position_type = it.type, count = it.count.toInt(),
                                        education = it.education, min_experience = it.minExp.toIntOrNull() ?: 0,
                                        age_range = it.age,
                                    )
                                },
                            ))
                            onSaved()
                        } catch (e: Exception) {
                            error = Api.humanError(e)
                        } finally { busy = false }
                    }
                },
                enabled = !busy,
            )
            Spacer(Modifier.height(24.dp))
        }
    }
}
