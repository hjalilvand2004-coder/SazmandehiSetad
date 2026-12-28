package ir.sazmandehi.setad.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import ir.sazmandehi.setad.data.*
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** جزئیات پرونده + اقدامات مجاز نقش فعلی (فرم‌های داخلی) */
@Composable
fun RequestDetailScreen(id: Int, onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    var d by remember { mutableStateOf<RequestDetailDto?>(null) }
    var error by remember { mutableStateOf("") }
    var okMsg by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }

    fun reload() {
        scope.launch {
            try { d = Api.client().requestDetail(id) } catch (e: Exception) { error = Api.humanError(e) }
        }
    }
    LaunchedEffect(id) { reload() }

    fun runAction(block: suspend () -> RequestDetailDto, success: String) {
        busy = true; error = ""; okMsg = ""
        scope.launch {
            try {
                d = block()
                okMsg = success
            } catch (e: Exception) {
                error = Api.humanError(e)
            } finally { busy = false }
        }
    }

    val r = d
    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        // سربرگ با دکمه بازگشت
        Column(
            Modifier
                .fillMaxWidth()
                .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink)))
                .padding(horizontal = 16.dp, vertical = 14.dp),
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("→", color = Color.White, fontSize = 20.sp,
                    modifier = Modifier.clickable { onBack() }.padding(end = 10.dp))
                Column(Modifier.weight(1f)) {
                    Text(r?.subject ?: "پرونده", color = Color.White, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp, maxLines = 2)
                    Text("${r?.requestNo.orEmpty()} — ${r?.companyOrg.orEmpty()}", color = Color.White.copy(alpha = 0.85f), fontSize = 11.5.sp)
                }
            }
            if (r != null) {
                Spacer(Modifier.height(9.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    StatusBadge(r.statusLabel, statusColor(r.status))
                    if (r.overdue) StatusBadge("⏳ خارج از مهلت", AuroraRed)
                    else r.daysLeft?.let { StatusBadge("⏳ ${it.fa()} روز تا مهلت", AuroraAmber) }
                }
            }
        }
        Spacer(Modifier.height(12.dp))
        Column(Modifier.padding(horizontal = 14.dp), verticalArrangement = Arrangement.spacedBy(11.dp)) {
            if (error.isNotBlank()) NoteBar(error)
            if (okMsg.isNotBlank()) NoteBar(okMsg, isError = false)

            if (r == null && error.isBlank()) LoadingBox()
            if (r != null) {
                // اطلاعات پایه
                AuroraCard {
                    Row {
                        KpiCard(r.structureSize.fa(), "ساختار مصوب", AuroraBlue, Modifier.weight(1f))
                        KpiCard(r.requestedSum.fa(), "درخواستی", AuroraPrimary, Modifier.weight(1f))
                        KpiCard(r.capMax.fa(), "سقف مجاز (۷۰٪)", AuroraTeal, Modifier.weight(1f))
                        KpiCard(r.applicants.size.fa(), "متقاضی", AuroraPink, Modifier.weight(1f))
                    }
                    if (r.description.isNotBlank()) {
                        Spacer(Modifier.height(10.dp))
                        Text(r.description, fontSize = 12.5.sp, color = mutedText(), lineHeight = 20.sp)
                    }
                    if (!r.withinCap) {
                        Spacer(Modifier.height(8.dp))
                        NoteBar("⚠️ درخواست بیش از سقف ۷۰٪ ساختار مصوب است", isError = true)
                    }
                }

                // پست‌های سازمانی
                if (r.positions.isNotEmpty()) {
                    SectionTitle("📌 پست‌های سازمانی (${r.positions.size.fa()})")
                    AuroraCard {
                        r.positions.forEachIndexed { i, p ->
                            if (i > 0) HorizontalDivider(color = cardBorder(), thickness = 0.7.dp)
                            Column(Modifier.padding(vertical = 8.dp)) {
                                Text(p.orgTitle, fontWeight = FontWeight.Bold, fontSize = 13.sp)
                                Text("شغل: ${p.jobTitle} — ${p.count.fa()} نفر", fontSize = 12.sp, color = mutedText())
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(top = 5.dp)) {
                                    StatusBadge(p.positionTypeLabel.ifBlank { p.positionType }, AuroraBlue)
                                    if (p.education.isNotBlank()) StatusBadge("🎓 ${p.education}", AuroraTeal)
                                    val approved = r.permit?.items?.firstOrNull { it.positionItemId == p.id }?.approvedCount
                                    if (approved != null) StatusBadge("✅ مجاز: ${approved.fa()}", AuroraGreen)
                                }
                            }
                        }
                    }
                }

                // مجوز جذب
                r.permit?.let { permit ->
                    SectionTitle("🏛️ مجوز جذب ستاد — ${permit.permitNo}")
                    AuroraCard {
                        Text("تاریخ صدور: ${permit.issueDate.ifBlank { "—" }}", fontSize = 12.sp, color = mutedText())
                        permit.items.forEach {
                            val pos = r.positions.firstOrNull { p -> p.id == it.positionItemId }
                            Text("• ${pos?.orgTitle ?: "—"}: ${it.approvedCount.fa()} نفر مجاز", fontSize = 12.5.sp)
                        }
                    }
                }

                // فرآیند TCG
                r.tcg?.let { tcg ->
                    SectionTitle("🧪 کارمندیابی (TCG) — قرارداد ${tcg.contractNo}")
                    AuroraCard {
                        Text("فراخوان: ${tcg.callTypeLabel.ifBlank { "ثبت نشده" }} — ${tcg.callDate}", fontSize = 12.5.sp)
                        if (tcg.callChannels.isNotBlank()) Text("کانال‌ها: ${tcg.callChannels}", fontSize = 12.sp, color = mutedText())
                    }
                }

                // متقاضیان
                if (r.applicants.isNotEmpty()) {
                    SectionTitle("👥 متقاضیان (${r.applicants.size.fa()}) — مرتب بر اساس امتیاز")
                    r.applicants.forEach { a -> ApplicantCard(a, r, busy, ::runAction) { reload() } }
                }

                // اقدامات نقش‌محور
                if (r.allowedActions.size > 1) {
                    SectionTitle("⚡ اقدامات شما")
                    ActionForms(r, busy, ::runAction)
                }

                // تاریخچه گردش کار
                SectionTitle("🕓 تاریخچه گردش کار")
                AuroraCard {
                    if (r.logs.isEmpty()) EmptyBox("لاگی ثبت نشده است")
                    r.logs.sortedByDescending { it.id }.forEachIndexed { i, lg ->
                        if (i > 0) HorizontalDivider(color = cardBorder(), thickness = 0.7.dp)
                        Column(Modifier.padding(vertical = 7.dp)) {
                            Text(lg.action, fontWeight = FontWeight.Bold, fontSize = 12.5.sp)
                            Text("${lg.actorRole} — ${lg.actorName}", fontSize = 11.sp, color = AuroraPrimary)
                            Text(fmtIso(lg.createdAt), fontSize = 10.5.sp, color = mutedText())
                            if (lg.comment.isNotBlank()) Text("💬 ${lg.comment}", fontSize = 11.5.sp, color = mutedText())
                        }
                    }
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

@Composable
fun SectionTitle(text: String) {
    Text(text, style = MaterialTheme.typography.titleMedium, color = MaterialTheme.colorScheme.onBackground)
}

@Composable
private fun ApplicantCard(a: ApplicantDto, r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit, reload: () -> Unit) {
    val acts = r.allowedActions
    var openForm by remember(a.id) { mutableStateOf(false) }
    AuroraCard {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(a.fullName, fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
                Text(a.position?.orgTitle ?: "—", fontSize = 11.sp, color = mutedText())
            }
            Column(horizontalAlignment = Alignment.End) {
                StatusBadge(a.statusLabel, applicantColor(a.status))
                a.totalScore?.let { Text("امتیاز: ${it.fa()}", fontSize = 11.5.sp, color = AuroraPrimary, fontWeight = FontWeight.Bold) }
            }
        }
        // نمرات TCG
        if (a.written != null || a.iq != null || a.interview != null) {
            Spacer(Modifier.height(7.dp))
            Text(
                "کتبی ${a.written?.fa() ?: "—"} | هوش ${a.iq?.fa() ?: "—"} | مصاحبه ${a.interview?.fa() ?: "—"} | شخصیت ${a.personality?.fa() ?: "—"}",
                fontSize = 11.sp, color = mutedText(),
            )
        }
        Spacer(Modifier.height(7.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalAlignment = Alignment.CenterVertically) {
            if (a.selected) StatusBadge("نفر برتر ⭐", AuroraPrimary)
            a.securityCheck?.let { StatusBadge("حراست: ${if (it.result == "CLEARED") "تأیید" else "رد"}", if (it.result == "CLEARED") AuroraTeal else AuroraRed) }
            a.selectionCheck?.let { StatusBadge("گزینش: ${if (it.result == "CLEARED") "تأیید" else "رد"}", if (it.result == "CLEARED") AuroraGreen else AuroraRed) }
            a.hiring?.let { StatusBadge("قرار: ${it.orderNo}", AuroraGreen) }
        }
        // اقدام روی متقاضی
        val canScore = "edit_scores" in acts
        val canSecurity = "security_check" in acts && a.securityCheck == null && a.status == "COMMITTEE_APPROVED"
        val canSelection = "selection_check" in acts && a.selectionCheck == null && a.status == "SECURITY_CLEARED"
        if (canScore || canSecurity || canSelection) {
            Spacer(Modifier.height(9.dp))
            Text(
                if (openForm) "بستن فرم ▲" else "ثبت/ویرایش نتایج این متقاضی ▼",
                fontSize = 12.sp, color = AuroraBlue, fontWeight = FontWeight.Bold,
                modifier = Modifier.clickable { openForm = !openForm },
            )
            if (openForm) {
                ApplicantActionForm(a, canScore, canSecurity, canSelection, busy, runAction)
            }
        }
    }
    Spacer(Modifier.height(8.dp))
}

/** فرم اقدام روی متقاضی: نمرات TCG / سنجش حراست / سنجش گزینش */
@Composable
private fun ApplicantActionForm(
    a: ApplicantDto,
    canScore: Boolean,
    canSecurity: Boolean,
    canSelection: Boolean,
    busy: Boolean,
    runAction: (suspend () -> RequestDetailDto, String) -> Unit,
) {
    var written by remember(a.id) { mutableStateOf(a.written?.toString() ?: "") }
    var iq by remember(a.id) { mutableStateOf(a.iq?.toString() ?: "") }
    var personality by remember(a.id) { mutableStateOf(a.personality?.toString() ?: "") }
    var interview by remember(a.id) { mutableStateOf(a.interview?.toString() ?: "") }
    var selected by remember(a.id) { mutableStateOf(a.selected) }
    var comment by remember(a.id) { mutableStateOf("") }

    Column(Modifier.padding(top = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (canScore) {
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                OutlinedField(written, { written = it }, "کتبی", Modifier.weight(1f), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                OutlinedField(iq, { iq = it }, "هوش", Modifier.weight(1f), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
            }
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                OutlinedField(personality, { personality = it }, "شخصیت", Modifier.weight(1f), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
                OutlinedField(interview, { interview = it }, "مصاحبه", Modifier.weight(1f), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal))
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("نفر برتر:", fontSize = 12.5.sp)
                Spacer(Modifier.width(8.dp))
                ChoiceChip("بله ⭐", selected) { selected = true }
                Spacer(Modifier.width(6.dp))
                ChoiceChip("خیر", !selected) { selected = false }
            }
            GradientButton(
                if (busy) "..." else "💾 ذخیره نمرات",
                {
                    fun f(s: String): Double? = s.toDoubleOrNull()
                    runAction({
                        Api.client().updateApplicant(
                            a.id,
                            ApplicantUpdateBody(f(written), f(iq), f(personality), f(interview), selected, null),
                        ).let { Api.client().requestDetail(it.id) }
                    }, "نمرات ذخیره شد")
                },
                enabled = !busy,
            )
        }
        if (canSecurity || canSelection) {
            Text("سنجش صلاحیت ${if (canSecurity) "حراستی" else "گزینشی"}:", fontSize = 12.5.sp, fontWeight = FontWeight.Bold)
            OutlinedField(comment, { comment = it }, "ملاحظات (اختیاری)", singleLine = false, minLines = 2)
            Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                Box(Modifier.weight(1f)) {
                    GradientButton("✅ تأیید صلاحیت", {
                        runAction({
                            if (canSecurity) Api.client().securityCheck(a.id, CheckBody("CLEARED", comment))
                            else Api.client().selectionCheck(a.id, CheckBody("CLEARED", comment))
                        }, "صلاحیت تأیید شد")
                    }, enabled = !busy)
                }
                Box(Modifier.weight(1f)) {
                    GradientButton("⛔ رد", {
                        runAction({
                            if (canSecurity) Api.client().securityCheck(a.id, CheckBody("REJECTED", comment))
                            else Api.client().selectionCheck(a.id, CheckBody("REJECTED", comment))
                        }, "متقاضی رد شد")
                    }, enabled = !busy)
                }
            }
        }
    }
}

/** فرم‌های اقدام گردش کار بر اساس allowed_actions */
@Composable
private fun ActionForms(r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit) {
    val acts = r.allowedActions
    if ("committee_review" in acts) CommitteeReviewForm(r, busy, runAction)
    if ("final_committee" in acts) FinalCommitteeForm(r, busy, runAction)
    if ("permit" in acts) PermitForm(r, busy, runAction)
    if ("hq_reject" in acts) {
        var comment by remember { mutableStateOf("") }
        AuroraCard {
            Text("رد درخواست در ستاد", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
            Spacer(Modifier.height(8.dp))
            OutlinedField(comment, { comment = it }, "دلیل رد (الزامی)", singleLine = false, minLines = 2)
            Spacer(Modifier.height(9.dp))
            GradientButton("⛔ رد درخواست", {
                runAction({ Api.client().hqReject(r.id, RejectBody(comment)) }, "درخواست رد شد")
            }, enabled = !busy && comment.isNotBlank())
        }
    }
    if ("submit" in acts) {
        GradientButton("📤 ارسال مکاتبه به گروه (شروع فرآیند)", {
            runAction({ Api.client().submitRequest(r.id) }, "درخواست به گروه ارسال شد")
        }, enabled = !busy)
    }
    if ("introduce_security" in acts) {
        GradientButton("🛡️ معرفی نفرات به حراست و گزینش", {
            runAction({ Api.client().introduceSecurity(r.id) }, "نفرات به حراست و گزینش معرفی شدند")
        }, enabled = !busy)
    }
    if ("send_docs" in acts) {
        GradientButton("📨 ارسال مستندات به منابع انسانی ستاد", {
            runAction({ Api.client().sendDocs(r.id) }, "مستندات ارسال شد")
        }, enabled = !busy)
    }
    if ("finalize" in acts) FinalizeForm(r, busy, runAction)
    if ("close" in acts) {
        var comment by remember { mutableStateOf("") }
        AuroraCard {
            Text("بستن درخواست بدون نتیجه", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
            Spacer(Modifier.height(7.dp))
            OutlinedField(comment, { comment = it }, "دلیل (اختیاری)")
            Spacer(Modifier.height(8.dp))
            GradientButton("🔒 بستن پرونده", {
                runAction({ Api.client().closeRequest(r.id, comment) }, "پرونده بسته شد")
            }, enabled = !busy)
        }
    }
    if ("tcg_start" in acts) {
        var contractNo by remember { mutableStateOf("") }
        AuroraCard {
            Text("شروع فرآیند کارمندیابی (TCG)", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
            Spacer(Modifier.height(8.dp))
            OutlinedField(contractNo, { contractNo = it }, "شماره قرارداد فراخوان", hint = "TCG-1404-001")
            Spacer(Modifier.height(8.dp))
            GradientButton("▶️ شروع فرآیند", {
                runAction({ Api.client().tcgStart(r.id, TcgStartBody(contractNo)) }, "فرآیند TCG آغاز شد")
            }, enabled = !busy && contractNo.isNotBlank())
        }
    }
    if ("call" in acts) {
        var callType by remember { mutableStateOf("LIMITED") }
        var callDate by remember { mutableStateOf("") }
        var channels by remember { mutableStateOf("") }
        AuroraCard {
            Text("ثبت فراخوان", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                ChoiceChip("محدود", callType == "LIMITED") { callType = "LIMITED" }
                ChoiceChip("عمومی", callType == "UNLIMITED") { callType = "UNLIMITED" }
            }
            Spacer(Modifier.height(8.dp))
            OutlinedField(callDate, { callDate = it }, "تاریخ فراخوان (شمسی)", hint = "۱۴۰۴/۰۷/۰۱")
            OutlinedField(channels, { channels = it }, "کانال‌های انتشار", hint = "سایت شرکت، روزنامه، شبکه‌های اجتماعی")
            Spacer(Modifier.height(9.dp))
            GradientButton("📢 ثبت فراخوان", {
                runAction({ Api.client().tcgCall(r.id, CallBody(callType, callDate, channels)) }, "فراخوان ثبت شد")
            }, enabled = !busy)
        }
    }
    if ("add_applicants" in acts) AddApplicantsForm(r, busy, runAction)
    if ("submit_results" in acts) {
        val selected = r.applicants.filter { it.selected }
        AuroraCard {
            Text("اعلام نتایج به شرکت", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
            Text(
                "نفرات برتر انتخاب‌شده: ${selected.size.fa()} نفر — پس از اعلام، پرونده برای کمیته مرحله ۲ ارسال می‌شود.",
                fontSize = 12.sp, color = mutedText(), modifier = Modifier.padding(top = 5.dp),
            )
            Spacer(Modifier.height(9.dp))
            GradientButton("🏁 اعلام نتایج", {
                runAction({ Api.client().submitResults(r.id) }, "نتایج به شرکت اعلام شد")
            }, enabled = !busy && selected.any { it.written != null && it.iq != null && it.interview != null })
        }
    }
}

@Composable
private fun CommitteeReviewForm(r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit) {
    var meetingDate by remember { mutableStateOf("") }
    var repName by remember { mutableStateOf("") }
    var present by remember { mutableStateOf(true) }
    var countsMatch by remember { mutableStateOf(true) }
    var justification by remember { mutableStateOf("") }
    var decision by remember { mutableStateOf("APPROVED") }
    var comment by remember { mutableStateOf("") }
    var delayReason by remember { mutableStateOf("") }

    AuroraCard {
        Text("برگزاری کمیته جذب مرحله ۱", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
        Text("سقف مجاز: ${r.capMax.fa()} نفر — درخواست: ${r.requestedSum.fa()} نفر", fontSize = 12.sp, color = mutedText())
        Spacer(Modifier.height(9.dp))
        OutlinedField(meetingDate, { meetingDate = it }, "تاریخ جلسه (شمسی)", hint = "۱۴۰۴/۰۶/۲۰")
        OutlinedField(repName, { repName = it }, "نام نماینده ستاد", hint = "نام و نام خانوادگی")
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            ChoiceChip("✅ تأیید کمیته", decision == "APPROVED") { decision = "APPROVED" }
            ChoiceChip("⛔ رد", decision == "REJECTED") { decision = "REJECTED" }
        }
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            ChoiceChip("حضور نماینده ستاد ✓", present) { present = !present }
            ChoiceChip("تطبیق تعداد ✓", countsMatch) { countsMatch = !countsMatch }
        }
        if (!countsMatch) {
            Spacer(Modifier.height(7.dp))
            OutlinedField(justification, { justification = it }, "توجیه عدم تطابق (الزامی در صورت عدم تطابق)", singleLine = false, minLines = 2)
        }
        if (r.overdue) {
            Spacer(Modifier.height(7.dp))
            OutlinedField(delayReason, { delayReason = it }, "دلیل تأخیر در تعیین تکلیف (الزامی)", singleLine = false, minLines = 2)
        }
        Spacer(Modifier.height(7.dp))
        OutlinedField(comment, { comment = it }, "ملاحظات صورتجلسه (اختیاری)", singleLine = false, minLines = 2)
        Spacer(Modifier.height(9.dp))
        GradientButton("🏛️ ثبت نتیجه کمیته", {
            runAction({
                Api.client().committeeReview(r.id, CommitteeReviewBody(
                    meetingDate, repName, present, countsMatch, justification, decision, comment, delayReason,
                ))
            }, "نتیجه کمیته ثبت شد")
        }, enabled = !busy && meetingDate.isNotBlank() && repName.isNotBlank())
    }
}

@Composable
private fun FinalCommitteeForm(r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit) {
    var meetingDate by remember { mutableStateOf("") }
    var repName by remember { mutableStateOf("") }
    var minutesNo by remember { mutableStateOf("") }
    val approved = remember { mutableStateMapOf<Int, Boolean>().apply { r.applicants.forEach { put(it.id, false) } } }

    AuroraCard {
        Text("کمیته جذب مرحله ۲ (صلاحیت حرفه‌ای نفرات برتر)", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
        Spacer(Modifier.height(8.dp))
        OutlinedField(meetingDate, { meetingDate = it }, "تاریخ جلسه (شمسی)")
        OutlinedField(repName, { repName = it }, "نام نماینده ستاد")
        OutlinedField(minutesNo, { minutesNo = it }, "شماره صورتجلسه (اختیاری)")
        Spacer(Modifier.height(8.dp))
        r.applicants.forEach { a ->
            Row(
                Modifier.fillMaxWidth().padding(vertical = 5.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Checkbox(checked = approved[a.id] == true, onCheckedChange = { approved[a.id] = it })
                Column(Modifier.weight(1f)) {
                    Text(a.fullName, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    Text("امتیاز: ${a.totalScore?.fa() ?: "—"}", fontSize = 11.sp, color = mutedText())
                }
            }
        }
        Spacer(Modifier.height(8.dp))
        GradientButton("🏛️ ثبت نفرات تأییدشده", {
            runAction({
                Api.client().finalCommittee(r.id, FinalCommitteeBody(
                    meetingDate, repName, true,
                    approved.filterValues { it }.keys.toList(), minutesNo, "",
                ))
            }, "نفرات برتر تأیید شدند")
        }, enabled = !busy && meetingDate.isNotBlank() && repName.isNotBlank() && approved.filterValues { it }.isNotEmpty())
    }
}

@Composable
private fun PermitForm(r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit) {
    var permitNo by remember { mutableStateOf("") }
    var issueDate by remember { mutableStateOf("") }
    val counts = remember { mutableStateMapOf<Int, String>().apply { r.positions.forEach { put(it.id, it.count.toString()) } } }

    AuroraCard {
        Text("صدور مجوز جذب به تفکیک پست", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
        Text("تعداد مجاز هر پست نمی‌تواند از درخواستی شرکت بیشتر باشد.", fontSize = 11.5.sp, color = mutedText())
        Spacer(Modifier.height(8.dp))
        OutlinedField(permitNo, { permitNo = it }, "شماره مجوز", hint = "HQ-1404-018")
        OutlinedField(issueDate, { issueDate = it }, "تاریخ صدور (شمسی)")
        Spacer(Modifier.height(8.dp))
        r.positions.forEach { p ->
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.padding(vertical = 4.dp)) {
                Column(Modifier.weight(1f)) {
                    Text(p.orgTitle, fontSize = 12.5.sp, fontWeight = FontWeight.Bold, maxLines = 1)
                    Text("درخواستی: ${p.count.fa()}", fontSize = 11.sp, color = mutedText())
                }
                Box(Modifier.width(90.dp)) {
                    OutlinedField(counts[p.id] ?: "", { counts[p.id] = it }, "مجاز", keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                }
            }
        }
        Spacer(Modifier.height(9.dp))
        GradientButton("🏛️ صدور مجوز جذب", {
            val items = r.positions.mapNotNull { p ->
                counts[p.id]?.toIntOrNull()?.let { PermitItemBody(p.id, it) }
            }
            runAction({ Api.client().issuePermit(r.id, PermitBody(permitNo, issueDate, "", items)) }, "مجوز جذب صادر شد")
        }, enabled = !busy && permitNo.isNotBlank())
    }
}

@Composable
private fun FinalizeForm(r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit) {
    val cleared = r.applicants.filter { it.status == "SELECTION_CLEARED" }
    if (cleared.isEmpty()) return
    val orderNos = remember { mutableStateMapOf<Int, String>().apply { cleared.forEach { put(it.id, "") } } }
    val startDates = remember { mutableStateMapOf<Int, String>().apply { cleared.forEach { put(it.id, "") } } }

    AuroraCard {
        Text("صدور قرار رسمی (نهایی‌سازی)", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
        Text("برای هر متقاضی تأییدشده شماره قرار رسمی و تاریخ شروع را ثبت کنید.", fontSize = 11.5.sp, color = mutedText())
        Spacer(Modifier.height(8.dp))
        cleared.forEach { a ->
            Column(Modifier.padding(vertical = 6.dp)) {
                Text("👤 ${a.fullName} — ${a.position?.orgTitle ?: ""}", fontSize = 12.5.sp, fontWeight = FontWeight.Bold)
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    Box(Modifier.weight(1f)) { OutlinedField(orderNos[a.id] ?: "", { orderNos[a.id] = it }, "شماره قرار") }
                    Box(Modifier.weight(1f)) { OutlinedField(startDates[a.id] ?: "", { startDates[a.id] = it }, "تاریخ شروع") }
                }
            }
        }
        Spacer(Modifier.height(9.dp))
        GradientButton("✍️ صدور قرار رسمی", {
            val hires = cleared.mapNotNull { a ->
                val no = orderNos[a.id].orEmpty()
                if (no.isBlank()) null
                else HireBody(a.id, no, startDates[a.id].orEmpty(), "")
            }
            runAction({ Api.client().finalize(r.id, FinalizeBody(hires)) }, "قرارهای رسمی صادر شد")
        }, enabled = !busy && cleared.any { orderNos[it.id].orEmpty().isNotBlank() })
    }
}

@Composable
private fun AddApplicantsForm(r: RequestDetailDto, busy: Boolean, runAction: (suspend () -> RequestDetailDto, String) -> Unit) {
    data class RowItem(val name: String = "", var posId: Int = 0, val edu: String = "", val exp: String = "", val phone: String = "")
    val rows = remember { mutableStateListOf(RowItem()) }

    AuroraCard {
        Text("ثبت متقاضیان فراخوان", fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
        Spacer(Modifier.height(8.dp))
        rows.forEachIndexed { i, row ->
            Column(Modifier.padding(vertical = 5.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text("متقاضی ${(i + 1).fa()}", fontSize = 12.sp, fontWeight = FontWeight.Bold, color = AuroraPrimary)
                    Spacer(Modifier.weight(1f))
                    if (rows.size > 1) Text("✕", color = AuroraRed, modifier = Modifier.clickable { rows.removeAt(i) })
                }
                OutlinedField(
                    row.name,
                    { rows[i] = rows[i].copy(name = it) },
                    "نام و نام خانوادگی",
                )
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    Box(Modifier.weight(1f)) {
                        OutlinedField(rows[i].edu, { rows[i] = rows[i].copy(edu = it) }, "تحصیلات")
                    }
                    Box(Modifier.weight(1f)) {
                        OutlinedField(rows[i].exp, { rows[i] = rows[i].copy(exp = it) }, "سابقه (سال)",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number))
                    }
                }
                Column {
                    Text("ردیف شغلی:", fontSize = 12.sp, color = mutedText())
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        r.positions.forEach { p ->
                            ChoiceChip(p.orgTitle.take(16), rows[i].posId == p.id) { rows[i] = rows[i].copy(posId = p.id) }
                        }
                    }
                }
            }
            HorizontalDivider(color = cardBorder(), thickness = 0.7.dp)
        }
        Text("＋ افزودن متقاضی دیگر", color = AuroraBlue, fontSize = 12.5.sp, fontWeight = FontWeight.Bold,
            modifier = Modifier.padding(top = 8.dp).clickable { rows.add(RowItem()) })
        Spacer(Modifier.height(9.dp))
        GradientButton("👥 ثبت متقاضیان", {
            val bodies = rows.filter { it.name.isNotBlank() }.map {
                ApplicantBody(it.name, "", it.phone, it.edu, "", it.exp.toIntOrNull() ?: 0,
                    if (it.posId == 0) r.positions.first().id else it.posId, "")
            }
            runAction({ Api.client().addApplicants(r.id, bodies) }, "متقاضیان ثبت شدند")
        }, enabled = !busy && rows.any { it.name.isNotBlank() && it.posId != 0 })
    }
}

/* ---------- کمکی ---------- */
fun fmtIso(iso: String?): String {
    if (iso.isNullOrBlank()) return "—"
    return try {
        val parsed = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).parse(iso.take(19))
        SimpleDateFormat("yyyy/MM/dd HH:mm", Locale.US).format(parsed ?: Date())
    } catch (e: Exception) {
        iso.take(16).replace('T', ' ')
    }
}
