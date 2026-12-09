
document.addEventListener("DOMContentLoaded", () => {
    const role = document.getElementById("role");
    const freelancerFields = document.getElementById("freelancer-fields");
    const clientFields = document.getElementById("client-fields");

    const professionalTitle = document.getElementById("professional_title");
    const clientType = document.getElementById("client_type");

    const organizationField = document.getElementById("organization-field");
    const organizationName = document.getElementById("organization_name");

    function updateRegistrationFields() {
        const selectedRole = role.value;

        freelancerFields.hidden = selectedRole !== "Freelancer";
        clientFields.hidden = selectedRole !== "Client";

        professionalTitle.required = selectedRole === "Freelancer";
        clientType.required = selectedRole === "Client";

        updateOrganizationField();
    }

    function updateOrganizationField() {
        const isOrganization = clientType.value === "Organization";

        organizationField.hidden = !isOrganization;
        organizationName.required = isOrganization;
    }

    role.addEventListener("change", updateRegistrationFields);
    clientType.addEventListener("change", updateOrganizationField);

    updateRegistrationFields();
});
