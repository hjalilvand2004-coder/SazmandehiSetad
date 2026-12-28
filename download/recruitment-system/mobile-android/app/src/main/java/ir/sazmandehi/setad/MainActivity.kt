package ir.sazmandehi.setad

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.unit.dp
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import ir.sazmandehi.setad.data.Session
import ir.sazmandehi.setad.data.UserDto
import ir.sazmandehi.setad.ui.screens.*
import ir.sazmandehi.setad.ui.theme.AuroraPink
import ir.sazmandehi.setad.ui.theme.AuroraPrimary
import ir.sazmandehi.setad.ui.theme.AuroraPrimaryDark
import ir.sazmandehi.setad.ui.theme.SazmandehiTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Session.init(applicationContext)
        setContent {
            SazmandehiTheme { AppRoot() }
        }
    }
}

data class TabItem(val id: String, val label: String, val icon: String)

@Composable
fun AppRoot() {
    val loggedIn = remember { mutableStateOf(Session.isLoggedIn) }
    if (!loggedIn.value) {
        LoginScreen(onSuccess = { loggedIn.value = true })
        return
    }
    val nav = rememberNavController()
    NavHost(nav, "main") {
        composable("main") {
            MainScaffold(
                onOpenRequest = { nav.navigate("detail/$it") },
                onNewRequest = { nav.navigate("new") },
                onLogout = {
                    Session.logout()
                    loggedIn.value = false
                },
            )
        }
        composable("detail/{id}") { backStack ->
            RequestDetailScreen(
                id = backStack.arguments?.getString("id")?.toIntOrNull() ?: 0,
                onBack = { nav.popBackStack() },
            )
        }
        composable("new") {
            NewRequestScreen(onBack = { nav.popBackStack() }, onSaved = { nav.popBackStack() })
        }
    }
}

@Composable
fun MainScaffold(onOpenRequest: (Int) -> Unit, onNewRequest: () -> Unit, onLogout: () -> Unit) {
    val user: UserDto? = Session.user
    val role = user?.role ?: ""
    val isCompany = role == "COMPANY"
    val canHr = listOf("COMPANY", "GROUP", "HQ_HR", "ADMIN").contains(role)
    val canReports = listOf("GROUP", "HQ_HR", "ADMIN", "TCG").contains(role)

    val tabs = buildList {
        add(TabItem("dashboard", "کارتابل", "🏠"))
        add(TabItem("requests", "درخواست‌ها", "📋"))
        if (canReports) add(TabItem("reports", "گزارش‌ها", "📊"))
        if (canHr) add(TabItem("hr", "منابع انسانی", "👥"))
        add(TabItem("more", "بیشتر", "⚙️"))
    }
    val current = remember { mutableStateOf("dashboard") }
    val refreshKey = remember { mutableIntStateOf(0) }

    Column(Modifier.fillMaxSize()) {
        Box(
            Modifier
                .fillMaxWidth()
                .background(Brush.linearGradient(listOf(AuroraPrimaryDark, AuroraPrimary, AuroraPink))),
        ) {
            Row(
                Modifier.padding(horizontal = 18.dp, vertical = 14.dp),
                verticalAlignment = androidx.compose.ui.Alignment.CenterVertically,
            ) {
                Text(
                    "🧑‍💼 سامانه جذب کارکنان",
                    style = MaterialTheme.typography.titleLarge,
                    color = androidx.compose.ui.graphics.Color.White,
                )
            }
        }
        Box(Modifier.weight(1f)) {
            when (current.value) {
                "dashboard" -> DashboardScreen(refreshKey.intValue, onOpenRequest)
                "requests" -> RequestsScreen(refreshKey.intValue, isCompany, onOpenRequest, onNewRequest)
                "reports" -> ReportsScreen()
                "hr" -> HrScreen()
                "more" -> MoreScreen(onLogout, onOpenRequest)
            }
        }
        BottomNav(tabs, current.value) { current.value = it }
    }
}

@Composable
private fun BottomNav(tabs: List<TabItem>, current: String, onSelect: (String) -> Unit) {
    NavigationBar(containerColor = MaterialTheme.colorScheme.surface, tonalElevation = 6.dp) {
        tabs.forEach { t ->
            NavigationBarItem(
                selected = current == t.id,
                onClick = { onSelect(t.id) },
                icon = { Text(t.icon) },
                label = { Text(t.label) },
            )
        }
    }
}
