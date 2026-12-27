package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.Api
import ir.sazmandehi.setad.data.RequestSummaryDto
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*

/** فهرست درخواست‌ها با فیلتر وضعیت + جست‌وجو + دکمه ثبت جدید (نقش شرکت) */
@Composable
fun RequestsScreen(refreshKey: Int, isCompany: Boolean, onOpenRequest: (Int) -> Unit, onNewRequest: () -> Unit) {
    var all by remember { mutableStateOf<List<RequestSummaryDto>>(emptyList()) }
    var error by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(true) }
    var statusFilter by remember { mutableStateOf("") }
    var query by remember { mutableStateOf("") }

    suspend fun load() {
        loading = true; error = ""
        try { all = Api.client().requests() } catch (e: Exception) { error = Api.humanError(e) }
        loading = false
    }

    LaunchedEffect(refreshKey) { load() }

    val filtered = all.filter { r ->
        (statusFilter.isBlank() || r.status == statusFilter) &&
            (query.isBlank() || r.subject.contains(query) || r.requestNo.contains(query) || r.companyOrg.contains(query))
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface()),
    ) {
        // سربرگ
        Column(
            Modifier
                .fillMaxWidth()
                .background(
                    androidx.compose.ui.graphics.Brush.linearGradient(
                        listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)
                    ),
                )
                .padding(horizontal = 16.dp, vertical = 16.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("درخواست‌های جذب", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
                    Text("${all.size.fa()} پرونده", color = Color.White.copy(alpha = 0.85f), fontSize = 12.sp)
                }
                if (isCompany) {
                    androidx.compose.material3.Surface(
                        onClick = onNewRequest,
                        shape = RoundedCornerShape(13.dp),
                        color = Color.White.copy(alpha = 0.18f),
                    ) {
                        Text(
                            "＋ ثبت درخواست", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 12.5.sp,
                            modifier = Modifier.padding(horizontal = 13.dp, vertical = 9.dp),
                        )
                    }
                }
            }
            Spacer(Modifier.height(10.dp))
            androidx.compose.material3.OutlinedTextField(
                value = query,
                onValueChange = { query = it },
                modifier = Modifier.fillMaxWidth(),
                placeholder = { Text("جست‌وجو: موضوع، شماره، شرکت", color = Color.White.copy(alpha = 0.7f), fontSize = 12.sp) },
                leadingIcon = { Text("🔍", fontSize = 15.sp) },
                singleLine = true,
                shape = RoundedCornerShape(13.dp),
                colors = androidx.compose.material3.OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = Color.White.copy(alpha = 0.6f),
                    unfocusedBorderColor = Color.White.copy(alpha = 0.3f),
                    focusedTextColor = Color.White,
                    unfocusedTextColor = Color.White,
                    cursorColor = Color.White,
                ),
            )
        }

        // چیپ فیلتر وضعیت‌ها
        LazyRow(
            Modifier
                .fillMaxWidth()
                .padding(horizontal = 12.dp, vertical = 9.dp),
            horizontalArrangement = Arrangement.spacedBy(7.dp),
        ) {
            val chips = listOf("" to "همه", "SUBMITTED" to "در انتظار گروه", "HQ_REVIEW" to "مجوز ستاد",
                "TCG_IN_PROGRESS" to "TCG", "SECURITY_IN_PROGRESS" to "حراست", "SELECTION_IN_PROGRESS" to "گزینش",
                "FINALIZED" to "قرار رسمی", "REJECTED_BY_GROUP" to "ردشده")
            items(chips.size) { i ->
                val (v, l) = chips[i]
                ChoiceChip(l, statusFilter == v) { statusFilter = v }
            }
        }

        if (error.isNotBlank()) {
            Box(Modifier.padding(horizontal = 14.dp)) { NoteBar(error) }
            Spacer(Modifier.height(8.dp))
        }
        if (loading) { LoadingBox() }

        LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(horizontal = 14.dp, vertical = 6.dp)) {
            items(filtered, key = { it.id }) { r ->
                AuroraCard(onClick = { onOpenRequest(r.id) }) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(r.requestNo, fontSize = 11.sp, color = AuroraPrimary, fontWeight = FontWeight.Bold)
                        Spacer(Modifier.weight(1f))
                        StatusBadge(r.statusLabel, statusColor(r.status))
                    }
                    Spacer(Modifier.height(6.dp))
                    Text(r.subject, fontWeight = FontWeight.Bold, fontSize = 13.5.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    Text(r.companyOrg, fontSize = 11.sp, color = mutedText())
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalAlignment = Alignment.CenterVertically) {
                        StatusBadge("👥 ${r.applicantsCount.fa()} متقاضی", AuroraBlue)
                        StatusBadge("📄 ${r.requestedSum.fa()} نفر", AuroraTeal)
                        if (r.hiredCount > 0) StatusBadge("✅ ${r.hiredCount.fa()} قرار", AuroraGreen)
                        if (r.overdue) StatusBadge("⏳ معوق", AuroraRed)
                    }
                }
                Spacer(Modifier.height(9.dp))
            }
            if (!loading && filtered.isEmpty() && error.isBlank()) {
                item { EmptyBox("پرونده‌ای با این فیلتر یافت نشد") }
            }
        }
    }
}
