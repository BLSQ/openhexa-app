import { gql } from "@apollo/client";
import Button from "core/components/Button/Button";
import Dialog from "core/components/Dialog";
import useForm from "core/hooks/useForm";
import { useEffect, useMemo } from "react";
import { useTranslation } from "next-i18next";
import Connections, {
  ConnectionForm,
  convertFieldsToInput,
  FieldForm,
  keepEmptySecrets,
} from "workspaces/helpers/connections";
import { UpdateConnectionFieldsDialog_ConnectionFragment } from "./UpdateConnectionFieldsDialog.generated";
import { ConnectionType, UpdateConnectionError } from "graphql/types";
import { useUpdateConnectionMutation } from "workspaces/graphql/mutations.generated";
import TestConnectionButton from "workspaces/features/TestConnectionButton/TestConnectionButton";
import Help from "workspaces/layouts/WorkspaceLayout/Help";

type UpdateConnectionFieldsDialogProps = {
  open: boolean;
  connection: UpdateConnectionFieldsDialog_ConnectionFragment;
  onClose(): void;
};

const UpdateConnectionFieldsDialog = (
  props: UpdateConnectionFieldsDialogProps,
) => {
  const { open, connection, onClose } = props;
  const { t } = useTranslation();
  const definition = useMemo(() => Connections[connection.type], [connection]);
  const [updateConnection] = useUpdateConnectionMutation();
  const form = useForm<ConnectionForm>({
    getInitialState() {
      // Secret inputs start empty even if the API returned the value, so it is never shown.
      if (connection.type === ConnectionType.Custom) {
        return {
          fields: connection.fields.map((field) => ({
            ...field,
            value: field.secret ? null : field.value,
            storedSecretCode: field.secret ? field.code : undefined,
          })),
        };
      }
      return Object.fromEntries(
        connection.fields.map((field) => [
          field.code,
          field.secret ? "" : (field.value ?? ""),
        ]),
      );
    },
    async onSubmit(values) {
      const { data } = await updateConnection({
        variables: {
          input: {
            id: connection.id,
            fields: keepEmptySecrets(
              connection.type === ConnectionType.Custom
                ? values.fields.map((field: FieldForm) => ({
                    code: field.code,
                    value: field.value,
                    secret: Boolean(field.secret),
                  }))
                : convertFieldsToInput(definition, values),
            ),
          },
        },
      });
      const errors = data?.updateConnection.errors ?? [];
      if (errors.includes(UpdateConnectionError.SecretValueRequired)) {
        throw new Error(
          t(
            "Enter the secret values again: they cannot be kept when the server address changes or when a field is no longer secret.",
          ),
        );
      }
      if (!data?.updateConnection.success) {
        throw new Error(t("An unexpected error occurred."));
      }
      onClose();
    },
  });

  useEffect(() => {
    if (open) {
      form.resetForm();
    }
  }, [open, form]);

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="max-w-4xl"
      onSubmit={form.handleSubmit}
    >
      <Dialog.Title>
        <span className="flex-1">
          {t("Update connection fields for {{name}}", {
            name: connection.name,
          })}
        </span>
        <Help
          links={[
            {
              label: t("About connections"),
              href: "https://docs.openhexa.com/connections/",
            },
          ]}
          placement="bottom-end"
          withPortal
        />
      </Dialog.Title>
      <Dialog.Content className="grid flex-1 grid-cols-2 gap-x-2 gap-y-4 ">
        <definition.Form form={form} editing />

        {form.submitError && (
          <p className={"my-2 text-sm text-red-600"}>{form.submitError}</p>
        )}
      </Dialog.Content>
      <Dialog.Actions>
        {connection.type !== ConnectionType.Custom && (
          <TestConnectionButton
            connectionType={connection.type}
            form={form}
            connectionId={connection.id}
          />
        )}
        <div className="flex-1" />
        <Button variant="white" onClick={onClose}>
          {t("Cancel")}
        </Button>
        <Button type="submit">{t("Save")}</Button>
      </Dialog.Actions>
    </Dialog>
  );
};

UpdateConnectionFieldsDialog.fragments = {
  connection: gql`
    fragment UpdateConnectionFieldsDialog_connection on Connection {
      id
      name
      type
      fields {
        code
        value
        secret
      }
    }
  `,
};

export default UpdateConnectionFieldsDialog;
