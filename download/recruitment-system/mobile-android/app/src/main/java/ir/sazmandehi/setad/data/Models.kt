package ir.sazmandehi.setad.data

import com.google.gson.TypeAdapter
import com.google.gson.annotations.JsonAdapter
import com.google.gson.annotations.SerializedName
import com.google.gson.stream.JsonReader
import com.google.gson.stream.JsonWriter

/**
 * مدل‌های API — بازسازی‌شده با @SerializedName مطابق بک‌اند.
 *
 * نکته مهم سازگاری: بک‌اندهای قدیمی «status_counts» را آبجکت {STATUS: تعداد}
 * می‌فرستند و بک‌اندهای جدید آرایه [{status,label,count}]؛ این آداپتر هر دو
 * شکل را به Map تبدیل می‌کند تا اپ با هر نسخه سرور کار کند.
 */
class StatusCountsAdapter : TypeAdapter<Map<String, Int>>() {
    override fun write(out: JsonWriter, value: Map<String, Int>?) {
        out.beginObject()
        value?.forEach { (k, v) -> out.name(k).value(v) }
        out.endObject()
    }

    override fun read(reader: JsonReader): Map<String, Int> {
        val out = mutableMapOf<String, Int>()
        when (reader.peek()) {
            com.google.gson.stream.JsonToken.BEGIN_OBJECT -> {
                reader.beginObject()
                while (reader.hasNext()) {
                    val key = reader.nextName()
                    when (reader.peek()) {
                        com.google.gson.stream.JsonToken.NUMBER -> out[key] = reader.nextInt()
                        com.google.gson.stream.JsonToken.BEGIN_OBJECT -> {
                            // [{status,label,count}] نباید اینجا باشد؛ ولی مقاوم باش
                            reader.skipValue()
                        }
                        else -> reader.skipValue()
                    }
                }
                reader.endObject()
            }
            com.google.gson.stream.JsonToken.BEGIN_ARRAY -> {
                reader.beginArray()
                while (reader.hasNext()) {
                    if (reader.peek() == com.google.gson.stream.JsonToken.BEGIN_OBJECT) {
                        var status = ""
                        var count = 0
                        reader.beginObject()
                        while (reader.hasNext()) {
                            when (reader.nextName()) {
                                "status" -> status = reader.nextString()
                                "count" -> {
                                    if (reader.peek() == com.google.gson.stream.JsonToken.NUMBER) {
                                        count = reader.nextInt()
                                    } else reader.skipValue()
                                }
                                else -> reader.skipValue()
                            }
                        }
                        reader.endObject()
                        if (status.isNotEmpty()) out[status] = count
                    } else reader.skipValue()
                }
                reader.endArray()
            }
            else -> reader.skipValue()
        }
        return out
    }
}

/* ---------- احراز هویت ---------- */
data class LoginRequest(val username: String = "", val password: String = "")

data class UserDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("username") val username: String = "",
    @SerializedName("full_name") val fullName: String = "",
    @SerializedName("role") val role: String = "",
    @SerializedName("role_label") val roleLabel: String = "",
    @SerializedName("org_name") val orgName: String? = null,
)

data class LoginResponse(
    @SerializedName("token") val token: String = "",
    @SerializedName("user") val user: UserDto = UserDto(),
)

/* ---------- داشبورد ---------- */
data class RequestSummaryDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("request_no") val requestNo: String = "",
    @SerializedName("company_org") val companyOrg: String = "",
    @SerializedName("subject") val subject: String = "",
    @SerializedName("status") val status: String = "",
    @SerializedName("status_label") val statusLabel: String = "",
    @SerializedName("action") val action: String? = null,
    @SerializedName("overdue") val overdue: Boolean = false,
    @SerializedName("days_left") val daysLeft: Double? = null,
    @SerializedName("deadline") val deadline: String? = null,
    @SerializedName("created_at") val createdAt: String? = null,
    @SerializedName("submitted_at") val submittedAt: String? = null,
    @SerializedName("structure_size") val structureSize: Int = 0,
    @SerializedName("separations_count") val separationsCount: Int = 0,
    @SerializedName("requested_sum") val requestedSum: Int = 0,
    @SerializedName("positions_count") val positionsCount: Int = 0,
    @SerializedName("applicants_count") val applicantsCount: Int = 0,
    @SerializedName("hired_count") val hiredCount: Int = 0,
    @SerializedName("permit_no") val permitNo: String? = null,
)

data class DashboardDto(
    @SerializedName("requests") val requests: List<RequestSummaryDto>? = null,
    @SerializedName("status_counts")
    @JsonAdapter(StatusCountsAdapter::class)
    val statusCounts: Map<String, Int> = emptyMap(),
    @SerializedName("tasks") val tasks: List<RequestSummaryDto>? = null,
    @SerializedName("kpi") val kpi: Map<String, Double>? = null,
    @SerializedName("overdue") val overdue: List<RequestSummaryDto>? = null,
)

/* ---------- درخواست‌ها ---------- */
data class PositionDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("org_title") val orgTitle: String = "",
    @SerializedName("job_title") val jobTitle: String = "",
    @SerializedName("count") val count: Int = 0,
    @SerializedName("position_type") val positionType: String = "",
    @SerializedName("position_type_label") val positionTypeLabel: String = "",
    @SerializedName("education") val education: String = "",
    @SerializedName("field") val field: String = "",
    @SerializedName("age_range") val ageRange: String = "",
    @SerializedName("min_experience") val minExperience: Int = 0,
    @SerializedName("classification_code") val classificationCode: String = "",
    @SerializedName("notes") val notes: String = "",
)

data class PermitItemDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("position_item_id") val positionItemId: Int = 0,
    @SerializedName("approved_count") val approvedCount: Int = 0,
)

data class PermitDto(
    @SerializedName("permit_no") val permitNo: String = "",
    @SerializedName("issue_date") val issueDate: String = "",
    @SerializedName("comment") val comment: String = "",
    @SerializedName("items") val items: List<PermitItemDto> = emptyList(),
)

data class TcgDto(
    @SerializedName("contract_no") val contractNo: String = "",
    @SerializedName("call_type") val callType: String = "",
    @SerializedName("call_type_label") val callTypeLabel: String = "",
    @SerializedName("call_date") val callDate: String = "",
    @SerializedName("call_channels") val callChannels: String = "",
    @SerializedName("results_submitted_at") val resultsSubmittedAt: String? = null,
)

data class CheckDto(
    @SerializedName("result") val result: String = "",
    @SerializedName("comment") val comment: String = "",
    @SerializedName("checked_at") val checkedAt: String = "",
)

data class HiringDto(
    @SerializedName("order_no") val orderNo: String = "",
    @SerializedName("start_date") val startDate: String = "",
    @SerializedName("note") val note: String = "",
    @SerializedName("issued_at") val issuedAt: String = "",
)

data class ApplicantDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("full_name") val fullName: String = "",
    @SerializedName("national_id") val nationalId: String = "",
    @SerializedName("phone") val phone: String = "",
    @SerializedName("education") val education: String = "",
    @SerializedName("field") val field: String = "",
    @SerializedName("experience_years") val experienceYears: Int = 0,
    @SerializedName("notes") val notes: String = "",
    @SerializedName("status") val status: String = "",
    @SerializedName("status_label") val statusLabel: String = "",
    @SerializedName("selected") val selected: Boolean = false,
    @SerializedName("total_score") val totalScore: Double? = null,
    @SerializedName("written") val written: Double? = null,
    @SerializedName("iq") val iq: Double? = null,
    @SerializedName("interview") val interview: Double? = null,
    @SerializedName("personality") val personality: Double? = null,
    @SerializedName("position") val position: PositionDto? = null,
    @SerializedName("security_check") val securityCheck: CheckDto? = null,
    @SerializedName("selection_check") val selectionCheck: CheckDto? = null,
    @SerializedName("hiring") val hiring: HiringDto? = null,
)

data class LogDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("action") val action: String = "",
    @SerializedName("actor_role") val actorRole: String = "",
    @SerializedName("actor_name") val actorName: String = "",
    @SerializedName("comment") val comment: String = "",
    @SerializedName("created_at") val createdAt: String = "",
)

data class CommitteeSessionDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("stage") val stage: Int = 0,
    @SerializedName("meeting_date") val meetingDate: String = "",
    @SerializedName("hq_representative_name") val hqRepName: String = "",
    @SerializedName("hq_representative_present") val hqRepPresent: Boolean = false,
    @SerializedName("counts_match_confirmed") val countsMatch: Boolean = true,
    @SerializedName("decision") val decision: String = "",
    @SerializedName("comment") val comment: String = "",
    @SerializedName("delay_reason") val delayReason: String = "",
    @SerializedName("minutes_no") val minutesNo: String = "",
)

data class RequestDetailDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("request_no") val requestNo: String = "",
    @SerializedName("company_org") val companyOrg: String = "",
    @SerializedName("subject") val subject: String = "",
    @SerializedName("description") val description: String = "",
    @SerializedName("status") val status: String = "",
    @SerializedName("status_label") val statusLabel: String = "",
    @SerializedName("structure_size") val structureSize: Int = 0,
    @SerializedName("separations_count") val separationsCount: Int = 0,
    @SerializedName("separations_detail") val separationsDetail: String = "",
    @SerializedName("requested_sum") val requestedSum: Int = 0,
    @SerializedName("cap_max") val capMax: Int = 0,
    @SerializedName("within_cap") val withinCap: Boolean = true,
    @SerializedName("overdue") val overdue: Boolean = false,
    @SerializedName("days_left") val daysLeft: Double? = null,
    @SerializedName("deadline") val deadline: String? = null,
    @SerializedName("created_at") val createdAt: String? = null,
    @SerializedName("positions") val positions: List<PositionDto> = emptyList(),
    @SerializedName("permit") val permit: PermitDto? = null,
    @SerializedName("tcg") val tcg: TcgDto? = null,
    @SerializedName("committee_sessions") val committeeSessions: List<CommitteeSessionDto> = emptyList(),
    @SerializedName("applicants") val applicants: List<ApplicantDto> = emptyList(),
    @SerializedName("allowed_actions") val allowedActions: List<String> = emptyList(),
    @SerializedName("logs") val logs: List<LogDto> = emptyList(),
)

/* ---------- ثبت درخواست — نام فیلدها همان کلیدهای JSON ---------- */
data class NewPosition(
    val org_title: String = "",
    val job_title: String = "",
    val position_type: String = "",
    val count: Int = 0,
    val education: String = "",
    val field: String = "",
    val age_range: String = "",
    val min_experience: Int = 0,
    val classification_code: String = "",
    val notes: String = "",
)

data class NewRequest(
    val subject: String = "",
    val description: String = "",
    val structure_size: Int = 0,
    val separations_count: Int = 0,
    val separations_detail: String = "",
    val org_unit_id: Int? = null,
    val org_unit_name: String = "",
    val positions: List<NewPosition> = emptyList(),
)

/* ---------- بدنه اقدامات ---------- */
data class CommitteeReviewBody(
    @SerializedName("meeting_date") val meetingDate: String = "",
    @SerializedName("hq_representative_name") val hqRepresentativeName: String = "",
    @SerializedName("hq_representative_present") val hqRepresentativePresent: Boolean = true,
    @SerializedName("counts_match_confirmed") val countsMatchConfirmed: Boolean = true,
    @SerializedName("mismatch_justification") val mismatchJustification: String = "",
    @SerializedName("decision") val decision: String = "APPROVED",
    @SerializedName("comment") val comment: String = "",
    @SerializedName("delay_reason") val delayReason: String = "",
)

data class FinalCommitteeBody(
    @SerializedName("meeting_date") val meetingDate: String = "",
    @SerializedName("hq_representative_name") val hqRepresentativeName: String = "",
    @SerializedName("hq_representative_present") val hqRepresentativePresent: Boolean = true,
    @SerializedName("approved_ids") val approvedIds: List<Int> = emptyList(),
    @SerializedName("minutes_no") val minutesNo: String = "",
    @SerializedName("comment") val comment: String = "",
)

data class PermitItemBody(
    @SerializedName("position_item_id") val positionItemId: Int = 0,
    @SerializedName("approved_count") val approvedCount: Int = 0,
)

data class PermitBody(
    @SerializedName("permit_no") val permitNo: String = "",
    @SerializedName("issue_date") val issueDate: String = "",
    @SerializedName("comment") val comment: String = "",
    @SerializedName("items") val items: List<PermitItemBody> = emptyList(),
)

data class RejectBody(val comment: String = "")

data class TcgStartBody(@SerializedName("contract_no") val contractNo: String = "")

data class CallBody(
    @SerializedName("call_type") val callType: String = "",
    @SerializedName("call_date") val callDate: String = "",
    @SerializedName("call_channels") val callChannels: String = "",
)

data class ApplicantBody(
    @SerializedName("full_name") val fullName: String = "",
    @SerializedName("national_id") val nationalId: String = "",
    @SerializedName("phone") val phone: String = "",
    @SerializedName("education") val education: String = "",
    @SerializedName("field") val field: String = "",
    @SerializedName("experience_years") val experienceYears: Int = 0,
    @SerializedName("position_item_id") val positionItemId: Int = 0,
    @SerializedName("notes") val notes: String = "",
)

data class ApplicantUpdateBody(
    @SerializedName("written") val written: Double? = null,
    @SerializedName("iq") val iq: Double? = null,
    @SerializedName("personality") val personality: Double? = null,
    @SerializedName("interview") val interview: Double? = null,
    @SerializedName("selected") val selected: Boolean? = null,
    @SerializedName("notes") val notes: String? = null,
)

data class CheckBody(val result: String = "", val comment: String = "")

data class HireBody(
    @SerializedName("applicant_id") val applicantId: Int = 0,
    @SerializedName("order_no") val orderNo: String = "",
    @SerializedName("start_date") val startDate: String = "",
    @SerializedName("note") val note: String = "",
)

data class FinalizeBody(
    @SerializedName("hires") val hires: List<HireBody> = emptyList(),
)

/* ---------- تشکیلات / منابع انسانی ---------- */
data class OrgStatsDto(
    @SerializedName("authorized") val authorized: Int = 0,
    @SerializedName("employees_active") val employeesActive: Int = 0,
    @SerializedName("vacancy") val vacancy: Int = 0,
    @SerializedName("fill_pct") val fillPct: Int = 0,
)

data class OrgUnitDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("name") val name: String = "",
    @SerializedName("code") val code: String = "",
    @SerializedName("unit_type") val unitType: String = "",
    @SerializedName("unit_type_label") val unitTypeLabel: String = "",
    @SerializedName("stats") val stats: OrgStatsDto? = null,
    @SerializedName("children") val children: List<OrgUnitDto> = emptyList(),
)

data class OrgTreeDto(
    @SerializedName("roots") val roots: List<OrgUnitDto> = emptyList(),
    @SerializedName("can_edit") val canEdit: Boolean = false,
    @SerializedName("employees_visible") val employeesVisible: Boolean = false,
)

data class OrgKpiDto(
    @SerializedName("org_name") val orgName: String = "",
    @SerializedName("authorized") val authorized: Int = 0,
    @SerializedName("active") val active: Int = 0,
    @SerializedName("vacancy") val vacancy: Int = 0,
    @SerializedName("fill_pct") val fillPct: Int = 0,
)

data class UnitRowDto(
    @SerializedName("org_name") val orgName: String = "",
    @SerializedName("unit") val unit: String = "",
    @SerializedName("authorized") val authorized: Int = 0,
    @SerializedName("employees_active") val employeesActive: Int = 0,
    @SerializedName("vacancy") val vacancy: Int = 0,
    @SerializedName("fill_pct") val fillPct: Int = 0,
)

data class TrendDto(
    @SerializedName("label") val label: String = "",
    @SerializedName("value") val value: Int = 0,
)

data class OrgSummaryDto(
    @SerializedName("orgs") val orgs: List<OrgKpiDto> = emptyList(),
    @SerializedName("units") val units: List<UnitRowDto> = emptyList(),
    @SerializedName("top_vacancy_units") val topVacancy: List<UnitRowDto> = emptyList(),
    @SerializedName("hire_trend") val hireTrend: List<TrendDto> = emptyList(),
    @SerializedName("employment_dist") val employmentDist: List<TrendDto> = emptyList(),
    @SerializedName("post_type_dist") val postTypeDist: List<TrendDto> = emptyList(),
)

data class EmployeeDto(
    @SerializedName("id") val id: Int = 0,
    @SerializedName("full_name") val fullName: String = "",
    @SerializedName("national_id") val nationalId: String = "",
    @SerializedName("personnel_code") val personnelCode: String = "",
    @SerializedName("org_unit_id") val orgUnitId: Int? = null,
    @SerializedName("org_unit_name") val orgUnitName: String = "",
    @SerializedName("org_position_id") val orgPositionId: Int? = null,
    @SerializedName("position_title") val positionTitle: String = "",
    @SerializedName("job_title") val jobTitle: String = "",
    @SerializedName("employment_type") val employmentType: String = "",
    @SerializedName("employment_type_label") val employmentTypeLabel: String = "",
    @SerializedName("status") val status: String = "",
    @SerializedName("status_label") val statusLabel: String = "",
    @SerializedName("education") val education: String = "",
    @SerializedName("hire_date") val hireDate: String = "",
)

data class KarsanjiUnitDto(
    @SerializedName("unit") val unit: String = "",
    @SerializedName("authorized") val authorized: Int = 0,
    @SerializedName("active") val active: Int = 0,
    @SerializedName("vacancy") val vacancy: Int = 0,
)

data class KarsanjiOrgDto(
    @SerializedName("org_name") val orgName: String = "",
    @SerializedName("authorized") val authorized: Int = 0,
    @SerializedName("active") val active: Int = 0,
    @SerializedName("vacancy") val vacancy: Int = 0,
    @SerializedName("fill_pct") val fillPct: Int = 0,
    @SerializedName("units") val units: List<KarsanjiUnitDto> = emptyList(),
)

data class KarsanjiDto(
    @SerializedName("status") val status: String = "",
    @SerializedName("synced_at") val syncedAt: String = "",
    @SerializedName("source") val source: String = "",
    @SerializedName("orgs") val orgs: List<KarsanjiOrgDto> = emptyList(),
)

/* ---------- گزارش‌ها ---------- */
data class ReportCatalogItem(
    @SerializedName("id") val id: String = "",
    @SerializedName("title") val title: String = "",
)

data class ReportEnvelope(
    @SerializedName("id") val id: String = "",
    @SerializedName("title") val title: String = "",
    @SerializedName("definition") val definition: String = "",
    @SerializedName("data") val data: Map<String, Any?> = emptyMap(),
)
