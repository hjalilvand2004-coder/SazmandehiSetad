package ir.sazmandehi.setad.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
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
import ir.sazmandehi.setad.data.OrgSummaryDto
import ir.sazmandehi.setad.data.OrgTreeDto
import ir.sazmandehi.setad.data.OrgUnitDto
import ir.sazmandehi.setad.ui.*
import ir.sazmandehi.setad.ui.theme.*

/** ساختار تشکیلاتی — درخت قابل بازشدن با نوار پرشدن ظرفیت + KPI سازمان‌ها */
@Composable
fun OrgScreen() {
    var tree by remember { mutableStateOf<OrgTreeDto?>(null) }
    var summary by remember { mutableStateOf<OrgSummaryDto?>(null) }
    var error by remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        try {
            tree = Api.client().orgTree()
            summary = Api.client().orgSummary()
        } catch (e: Exception) { error = Api.humanError(e) }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(bgSurface())
            .verticalScroll(rememberScrollState()),
    ) {
        GradientHeader("ساختار و تشکیلات", subtitle = "روی هر واحد بزنید تا زیرمجموعه‌ها باز شود")
        Spacer(Modifier.height(12.dp))
        if (error.isNotBlank()) { Box(Modifier.padding(horizontal = 14.dp)) { NoteBar(error) }; Spacer(Modifier.height(10.dp)) }
        if (tree == null && error.isBlank()) LoadingBox()

        summary?.orgs?.forEach { o ->
            Box(Modifier.padding(horizontal = 14.dp)) {
                Row(
                    Modifier
                        .fillMaxWidth()
                        .background(cardSurface(), androidx.compose.foundation.shape.RoundedCornerShape(16.dp))
                        .border(1.dp, cardBorder(), androidx.compose.foundation.shape.RoundedCornerShape(16.dp))
                        .padding(13.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column(Modifier.weight(1f)) {
                        Text(o.orgName, fontWeight = FontWeight.Bold, fontSize = 13.5.sp)
                        Spacer(Modifier.height(6.dp))
                        FillBar(o.fillPct, if (o.fillPct >= 90) AuroraGreen else AuroraAmber)
                    }
                    Column(horizontalAlignment = Alignment.End) {
                        Text("${o.fillPct.fa()}٪", color = if (o.fillPct >= 90) AuroraGreen else AuroraAmber, fontWeight = FontWeight.ExtraBold, fontSize = 17.sp)
                        Text("${o.active.fa()}/${o.authorized.fa()} — کمبود ${o.vacancy.fa()}", fontSize = 10.5.sp, color = mutedText())
                    }
                }
            }
            Spacer(Modifier.height(9.dp))
        }

        Text("🏢 درخت واحدها", style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp))
        tree?.roots?.forEach { root -> UnitNode(root, 0) }
        Spacer(Modifier.height(26.dp))
    }
}

@Composable
private fun UnitNode(node: OrgUnitDto, depth: Int) {
    var open by remember { mutableStateOf(depth < 1) }
    Column(Modifier.padding(start = (depth * 14).dp, end = 12.dp, top = 5.dp)) {
        Row(
            Modifier
                .fillMaxWidth()
                .background(cardSurface(), androidx.compose.foundation.shape.RoundedCornerShape(13.dp))
                .border(1.dp, if (node.unitType == "COMPANY") AuroraPrimary.copy(alpha = 0.5f) else cardBorder(), androidx.compose.foundation.shape.RoundedCornerShape(13.dp))
                .clickable { open = !open }
                .padding(horizontal = 11.dp, vertical = 9.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(if (open) "📂" else "📁", fontSize = 15.sp)
            Spacer(Modifier.width(8.dp))
            Column(Modifier.weight(1f)) {
                Text(node.name, fontWeight = FontWeight.Bold, fontSize = 12.5.sp, maxLines = 1)
                Text(
                    "${node.unitTypeLabel} • ${(node.stats?.employeesActive ?: 0).fa()}/${(node.stats?.authorized ?: 0).fa()} نفر",
                    fontSize = 10.5.sp, color = mutedText(),
                )
            }
            if ((node.stats?.vacancy ?: 0) > 0) StatusBadge("کمبود ${(node.stats?.vacancy ?: 0).fa()}", AuroraAmber)
            Text(if (open) "▲" else "▼", fontSize = 11.sp, color = mutedText())
        }
        AnimatedVisibility(visible = open) {
            Column {
                node.children.forEach { UnitNode(it, depth + 1) }
            }
        }
    }
}
